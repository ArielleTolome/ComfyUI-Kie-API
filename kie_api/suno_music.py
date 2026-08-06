"""KIE Suno music generation helper (v1 create-only)."""

import json
import time
from typing import Any

import torch
from .auth import _load_api_key

try:
    from comfy.utils import ProgressBar as _ComfyProgressBar
except Exception:
    _ComfyProgressBar = None
from .audio import _audio_bytes_to_comfy_audio
from .images import _download_image, _image_bytes_to_tensor
from .http import TransientKieError, requests
from .log import _log

GENERATE_URL = "https://api.kie.ai/api/v1/generate"
RECORD_INFO_URL = "https://api.kie.ai/api/v1/generate/record-info"
MODEL_OPTIONS = ["V4", "V4_5", "V4_5PLUS", "V4_5ALL", "V5", "V5_5"]
VOCAL_GENDER_OPTIONS = ["m", "f"]
POLLABLE_STATES = {"PENDING", "TEXT_SUCCESS", "FIRST_SUCCESS"}
SUCCESS_STATE = "SUCCESS"
FAIL_STATES = {
    "CREATE_TASK_FAILED",
    "GENERATE_AUDIO_FAILED",
    "CALLBACK_EXCEPTION",
    "SENSITIVE_WORD_ERROR",
}


def _format_record_for_output(record: dict[str, Any]) -> str:
    try:
        record_copy = json.loads(json.dumps(record))
    except TypeError:
        record_copy = dict(record)

    param_value = record_copy.get("param")
    if isinstance(param_value, str):
        try:
            record_copy["param"] = json.loads(param_value)
        except json.JSONDecodeError:
            record_copy["param"] = param_value

    return json.dumps(record_copy, indent=2, ensure_ascii=False, default=str)


def _validate_length(field_name: str, value: str | None, max_len: int) -> None:
    if value is None:
        return
    if len(value) > max_len:
        raise RuntimeError(f"{field_name} exceeds max length of {max_len} characters.")


def _max_prompt_len(model: str) -> int:
    return 3000 if model == "V4" else 5000


def _max_style_len(model: str) -> int:
    return 200 if model == "V4" else 1000


def _fetch_music_record(api_key: str, task_id: str) -> dict[str, Any]:
    try:
        response = requests.get(
            RECORD_INFO_URL,
            headers={"Authorization": f"Bearer {api_key}"},
            params={"taskId": task_id},
            timeout=30,
        )
    except requests.RequestException as exc:
        raise RuntimeError(f"Failed to call record-info endpoint: {exc}") from exc

    if response.status_code == 429 or response.status_code >= 500:
        raise TransientKieError(
            f"record-info returned HTTP {response.status_code}: {response.text}",
            status_code=response.status_code,
        )

    try:
        payload_json: Any = response.json()
    except json.JSONDecodeError as exc:
        raise RuntimeError("record-info endpoint did not return valid JSON.") from exc

    if payload_json.get("code") != 200:
        message = payload_json.get("msg") or payload_json.get("message")
        raise RuntimeError(f"record-info returned error code {payload_json.get('code')}: {message}")

    data = payload_json.get("data")
    if data is None:
        raise RuntimeError("record-info endpoint returned no data field.")

    return data


def _extract_audio_urls(record_data: dict[str, Any]) -> list[str]:
    urls: list[str] = []

    # Callback-style payload: data.data[].audio_url
    items = record_data.get("data")
    if isinstance(items, list):
        for item in items:
            if isinstance(item, dict):
                audio_url = item.get("audio_url") or item.get("audioUrl")
                stream_url = item.get("stream_audio_url") or item.get("streamAudioUrl")
                if audio_url:
                    urls.append(audio_url)
                elif stream_url:
                    urls.append(stream_url)

    # record-info payload: data.response.sunoData[].audioUrl
    response = record_data.get("response")
    if isinstance(response, dict):
        suno_data = response.get("sunoData")
        if isinstance(suno_data, list):
            for item in suno_data:
                if isinstance(item, dict):
                    audio_url = item.get("audioUrl") or item.get("audio_url")
                    stream_url = item.get("streamAudioUrl") or item.get("stream_audio_url")
                    if audio_url:
                        urls.append(audio_url)
                    elif stream_url:
                        urls.append(stream_url)

    # direct field fallback
    if not urls and isinstance(record_data, dict):
        audio_url = record_data.get("audio_url") or record_data.get("audioUrl")
        if audio_url:
            urls.append(audio_url)

    if not urls:
        raise RuntimeError("No audio_url found in record-info response.")
    return urls


def _extract_image_urls(record_data: dict[str, Any]) -> list[str]:
    urls: list[str] = []

    # Callback-style payload: data.data[].image_url
    items = record_data.get("data")
    if isinstance(items, list):
        for item in items:
            if isinstance(item, dict):
                image_url = item.get("image_url") or item.get("imageUrl")
                if image_url:
                    urls.append(image_url)

    # record-info payload: data.response.sunoData[].imageUrl
    response = record_data.get("response")
    if isinstance(response, dict):
        suno_data = response.get("sunoData")
        if isinstance(suno_data, list):
            for item in suno_data:
                if isinstance(item, dict):
                    image_url = item.get("imageUrl") or item.get("image_url")
                    if image_url:
                        urls.append(image_url)

    # direct field fallback
    if not urls and isinstance(record_data, dict):
        image_url = record_data.get("image_url") or record_data.get("imageUrl")
        if image_url:
            urls.append(image_url)

    return urls


def _poll_music_until_complete(
    api_key: str,
    task_id: str,
    poll_interval_s: float,
    timeout_s: int,
    log: bool,
) -> dict[str, Any]:
    start_time = time.time()
    last_state = None
    pbar = _ComfyProgressBar(timeout_s) if _ComfyProgressBar is not None else None

    while True:
        elapsed = time.time() - start_time
        if pbar is not None:
            pbar.update_absolute(min(int(elapsed), timeout_s - 1), timeout_s)
        if elapsed > timeout_s:
            raise RuntimeError(f"Task {task_id} timed out after {timeout_s}s.")

        record = _fetch_music_record(api_key, task_id)
        state = record.get("status") or record.get("state") or record.get("callbackType")

        if log and state != last_state:
            _log(log, f"Suno task {task_id} state: {state}")
            last_state = state

        if state == SUCCESS_STATE or state == "complete":
            if pbar is not None:
                pbar.update_absolute(timeout_s, timeout_s)
            return record
        if state in FAIL_STATES or state == "error":
            raise RuntimeError(f"Suno task {task_id} failed with state: {state}")

        if state in POLLABLE_STATES or state is None:
            time.sleep(poll_interval_s)
            continue

        # Unknown state, keep polling conservatively
        time.sleep(poll_interval_s)


def run_suno_generate(
    *,
    prompt: str,
    custom_mode: bool,
    instrumental: bool,
    model: str,
    style: str | None = None,
    title: str | None = None,
    negative_tags: str | None = None,
    vocal_gender: str | None = None,
    style_weight: float | None = None,
    weirdness_constraint: float | None = None,
    audio_weight: float | None = None,
    poll_interval_s: float = 30.0,
    timeout_s: int = 1800,
    log: bool = True,
) -> tuple[dict, dict, str, torch.Tensor, torch.Tensor]:
    """Create a Suno music generation task and return two audio outputs + formatted record-info JSON + two cover images."""
    if model not in MODEL_OPTIONS:
        raise RuntimeError("Invalid model. Use the pinned enum options.")
    if vocal_gender and vocal_gender not in VOCAL_GENDER_OPTIONS:
        raise RuntimeError("vocal_gender must be 'm' or 'f'.")
    callback_url = "https://example.com/kie-suno-callback"

    prompt_text = (prompt or "").strip()
    style_text = (style or "").strip()
    title_text = (title or "").strip()

    if custom_mode:
        if not style_text:
            raise RuntimeError("style is required when custom_mode is enabled.")
        if not title_text:
            raise RuntimeError("title is required when custom_mode is enabled.")
        if not instrumental and not prompt_text:
            raise RuntimeError("prompt (lyrics) is required when custom_mode is enabled and instrumental is false.")
        _validate_length("prompt", prompt_text, _max_prompt_len(model))
        _validate_length("style", style_text, _max_style_len(model))
        _validate_length("title", title_text, 80)
    else:
        if not prompt_text:
            raise RuntimeError("prompt is required when custom_mode is disabled.")
        _validate_length("prompt", prompt_text, 500)
        # Spec says other fields should be empty in non-custom mode.
        if any([style_text, title_text, negative_tags, vocal_gender]):
            raise RuntimeError("style/title/negative_tags/vocal_gender must be empty when custom_mode is false.")

    payload: dict[str, Any] = {
        "prompt": prompt_text,
        "customMode": bool(custom_mode),
        "instrumental": bool(instrumental),
        "model": model,
        "callBackUrl": callback_url,
    }
    if style_text:
        payload["style"] = style_text
    if title_text:
        payload["title"] = title_text
    if negative_tags:
        payload["negativeTags"] = negative_tags
    if vocal_gender:
        payload["vocalGender"] = vocal_gender
    if style_weight is not None:
        payload["styleWeight"] = style_weight
    if weirdness_constraint is not None:
        payload["weirdnessConstraint"] = weirdness_constraint
    if audio_weight is not None:
        payload["audioWeight"] = audio_weight

    api_key = _load_api_key()
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

    try:
        response = requests.post(GENERATE_URL, headers=headers, json=payload, timeout=60)
    except requests.RequestException as exc:
        raise RuntimeError(f"Failed to call Suno generate endpoint: {exc}") from exc

    if response.status_code == 429 or response.status_code >= 500:
        raise TransientKieError(
            f"generate returned HTTP {response.status_code}: {response.text}",
            status_code=response.status_code,
        )

    try:
        payload_json: Any = response.json()
    except json.JSONDecodeError as exc:
        raise RuntimeError("generate endpoint did not return valid JSON.") from exc

    if payload_json.get("code") != 200:
        message = payload_json.get("msg") or payload_json.get("message")
        raise RuntimeError(f"generate endpoint returned error code {payload_json.get('code')}: {message}")

    task_id = (payload_json.get("data") or {}).get("taskId")
    if not task_id:
        raise RuntimeError("generate endpoint did not return a taskId.")

    if log:
        _log(log, f"Suno task created: {task_id} (model={model})")

    record = _poll_music_until_complete(
        api_key,
        task_id,
        poll_interval_s=poll_interval_s,
        timeout_s=timeout_s,
        log=log,
    )
    if log:
        _log(log, f"Suno record-info response keys: {list(record.keys())}")
    audio_urls = _extract_audio_urls(record)
    if len(audio_urls) < 2:
        raise RuntimeError("Expected two audio_url entries in record-info response.")
    audio_url_1 = audio_urls[0]
    audio_url_2 = audio_urls[1]
    if log:
        _log(log, f"Suno audio URL 1: {audio_url_1}")
        _log(log, f"Suno audio URL 2: {audio_url_2}")

    try:
        response_1 = requests.get(audio_url_1, timeout=180)
        response_2 = requests.get(audio_url_2, timeout=180)
    except requests.RequestException as exc:
        raise RuntimeError(f"Failed to download audio: {exc}") from exc
    if response_1.status_code != 200:
        raise RuntimeError(f"Failed to download audio 1 (status code {response_1.status_code}).")
    if response_2.status_code != 200:
        raise RuntimeError(f"Failed to download audio 2 (status code {response_2.status_code}).")

    audio_bytes_1 = response_1.content
    audio_bytes_2 = response_2.content

    audio_output_1 = _audio_bytes_to_comfy_audio(audio_bytes_1, "audio_1.mp3")
    audio_output_2 = _audio_bytes_to_comfy_audio(audio_bytes_2, "audio_2.mp3")
    try:
        import torch
        for audio_output in (audio_output_1, audio_output_2):
            waveform = audio_output.get("waveform")
            if not isinstance(waveform, torch.Tensor):
                waveform = torch.as_tensor(waveform)
            if waveform.ndim == 1:
                waveform = waveform.unsqueeze(0)
            if waveform.ndim == 2:
                waveform = waveform.unsqueeze(0)
            audio_output["waveform"] = waveform
    except Exception as exc:
        raise RuntimeError(f"Failed to normalize audio waveform for ComfyUI: {exc}") from exc
    if log:
        waveform_1 = audio_output_1.get("waveform")
        shape_1 = getattr(waveform_1, "shape", None)
        _log(log, f"Suno audio 1 waveform shape: {shape_1}")
        waveform_2 = audio_output_2.get("waveform")
        shape_2 = getattr(waveform_2, "shape", None)
        _log(log, f"Suno audio 2 waveform shape: {shape_2}")

    image_urls = _extract_image_urls(record)
    if len(image_urls) < 2:
        raise RuntimeError("Expected two image_url entries in record-info response.")
    image_url_1 = image_urls[0]
    image_url_2 = image_urls[1]
    if log:
        _log(log, f"Suno cover image URL 1: {image_url_1}")
        _log(log, f"Suno cover image URL 2: {image_url_2}")
    try:
        image_bytes_1 = _download_image(image_url_1)
        image_tensor_1 = _image_bytes_to_tensor(image_bytes_1)
        image_bytes_2 = _download_image(image_url_2)
        image_tensor_2 = _image_bytes_to_tensor(image_bytes_2)
    except Exception as exc:
        raise RuntimeError(f"Failed to download cover image: {exc}") from exc

    return audio_output_1, audio_output_2, _format_record_for_output(record), image_tensor_1, image_tensor_2



EXTEND_URL = "https://api.kie.ai/api/v1/generate/extend"


def run_suno_extend(
    *,
    audio_id: str,
    model: str,
    default_param_flag: bool = False,
    prompt: str = "",
    style: str = "",
    title: str = "",
    continue_at: float = 0.0,
    instrumental: bool = False,
    negative_tags: str | None = None,
    vocal_gender: str | None = None,
    poll_interval_s: float = 30.0,
    timeout_s: int = 1800,
    log: bool = True,
) -> tuple[dict, dict, str, torch.Tensor, torch.Tensor]:
    """Extend an existing Suno track by audioId. Same return shape as run_suno_generate."""
    if model not in MODEL_OPTIONS:
        raise RuntimeError("Invalid model. Use the pinned enum options.")
    audio_id = (audio_id or "").strip()
    if not audio_id:
        raise RuntimeError("audio_id is required for Suno extend.")

    callback_url = "https://example.com/kie-suno-callback"
    payload: dict[str, Any] = {
        "defaultParamFlag": bool(default_param_flag),
        "audioId": audio_id,
        "model": model,
        "callBackUrl": callback_url,
    }

    if default_param_flag:
        prompt_text = (prompt or "").strip()
        style_text = (style or "").strip()
        title_text = (title or "").strip()
        if continue_at is None or float(continue_at) <= 0:
            raise RuntimeError("continue_at must be > 0 when default_param_flag is true.")
        if not style_text or not title_text:
            raise RuntimeError("style and title are required when default_param_flag is true.")
        if not instrumental and not prompt_text:
            raise RuntimeError("prompt is required when default_param_flag is true and instrumental is false.")
        _validate_length("prompt", prompt_text, _max_prompt_len(model))
        _validate_length("style", style_text, _max_style_len(model))
        _validate_length("title", title_text, 100)
        payload["continueAt"] = float(continue_at)
        payload["style"] = style_text
        payload["title"] = title_text
        if prompt_text:
            payload["prompt"] = prompt_text
        payload["instrumental"] = bool(instrumental)
        if negative_tags:
            payload["negativeTags"] = negative_tags
        if vocal_gender:
            if vocal_gender not in VOCAL_GENDER_OPTIONS:
                raise RuntimeError("vocal_gender must be 'm' or 'f'.")
            payload["vocalGender"] = vocal_gender

    api_key = _load_api_key()
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    try:
        response = requests.post(EXTEND_URL, headers=headers, json=payload, timeout=60)
    except requests.RequestException as exc:
        raise RuntimeError(f"Failed to call Suno extend endpoint: {exc}") from exc

    if response.status_code == 429 or response.status_code >= 500:
        raise TransientKieError(
            f"extend returned HTTP {response.status_code}: {response.text}",
            status_code=response.status_code,
        )
    try:
        payload_json: Any = response.json()
    except json.JSONDecodeError as exc:
        raise RuntimeError("extend endpoint did not return valid JSON.") from exc
    if payload_json.get("code") != 200:
        message = payload_json.get("msg") or payload_json.get("message")
        raise RuntimeError(f"extend endpoint returned error code {payload_json.get('code')}: {message}")

    task_id = (payload_json.get("data") or {}).get("taskId")
    if not task_id:
        raise RuntimeError("extend endpoint did not return a taskId.")
    _log(log, f"Suno extend task created: {task_id} (model={model}, audioId={audio_id})")

    record = _poll_music_until_complete(
        api_key, task_id, poll_interval_s=poll_interval_s, timeout_s=timeout_s, log=log
    )
    audio_urls = _extract_audio_urls(record)
    if len(audio_urls) < 2:
        # some extend responses may return 1 track — pad with first
        if len(audio_urls) == 1:
            audio_urls = [audio_urls[0], audio_urls[0]]
        else:
            raise RuntimeError("Expected audio_url entries in extend record-info response.")
    try:
        response_1 = requests.get(audio_urls[0], timeout=180)
        response_2 = requests.get(audio_urls[1], timeout=180)
    except requests.RequestException as exc:
        raise RuntimeError(f"Failed to download extended audio: {exc}") from exc
    if response_1.status_code != 200 or response_2.status_code != 200:
        raise RuntimeError("Failed to download extended audio files.")

    audio_output_1 = _audio_bytes_to_comfy_audio(response_1.content, "audio_1.mp3")
    audio_output_2 = _audio_bytes_to_comfy_audio(response_2.content, "audio_2.mp3")
    try:
        import torch as _torch
        for audio_output in (audio_output_1, audio_output_2):
            waveform = audio_output.get("waveform")
            if not isinstance(waveform, _torch.Tensor):
                waveform = _torch.as_tensor(waveform)
            if waveform.ndim == 1:
                waveform = waveform.unsqueeze(0)
            if waveform.ndim == 2:
                waveform = waveform.unsqueeze(0)
            audio_output["waveform"] = waveform
    except Exception as exc:
        raise RuntimeError(f"Failed to normalize audio waveform for ComfyUI: {exc}") from exc

    image_urls = _extract_image_urls(record)
    if len(image_urls) < 2:
        # synthesize blank covers if missing
        blank = torch.zeros((1, 64, 64, 3), dtype=torch.float32)
        image_tensor_1 = blank
        image_tensor_2 = blank.clone()
    else:
        image_tensor_1 = _image_bytes_to_tensor(_download_image(image_urls[0]))
        image_tensor_2 = _image_bytes_to_tensor(_download_image(image_urls[1]))

    return audio_output_1, audio_output_2, _format_record_for_output(record), image_tensor_1, image_tensor_2



COVER_GENERATE_URL = "https://api.kie.ai/api/v1/suno/cover/generate"
COVER_RECORD_URL = "https://api.kie.ai/api/v1/suno/cover/record-info"
VOCAL_GENERATE_URL = "https://api.kie.ai/api/v1/vocal-removal/generate"
VOCAL_RECORD_URL = "https://api.kie.ai/api/v1/vocal-removal/record-info"


def _post_json(url: str, api_key: str, payload: dict[str, Any]) -> dict[str, Any]:
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    try:
        response = requests.post(url, headers=headers, json=payload, timeout=60)
    except requests.RequestException as exc:
        raise RuntimeError(f"Failed to call {url}: {exc}") from exc
    if response.status_code == 429 or response.status_code >= 500:
        raise TransientKieError(
            f"{url} returned HTTP {response.status_code}: {response.text}",
            status_code=response.status_code,
        )
    try:
        payload_json: Any = response.json()
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"{url} did not return valid JSON.") from exc
    if payload_json.get("code") != 200:
        message = payload_json.get("msg") or payload_json.get("message")
        raise RuntimeError(f"{url} returned error code {payload_json.get('code')}: {message}")
    return payload_json


def _get_json(url: str, api_key: str, params: dict[str, Any]) -> dict[str, Any]:
    headers = {"Authorization": f"Bearer {api_key}"}
    try:
        response = requests.get(url, headers=headers, params=params, timeout=30)
    except requests.RequestException as exc:
        raise RuntimeError(f"Failed to call {url}: {exc}") from exc
    if response.status_code == 429 or response.status_code >= 500:
        raise TransientKieError(
            f"{url} returned HTTP {response.status_code}: {response.text}",
            status_code=response.status_code,
        )
    try:
        payload_json: Any = response.json()
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"{url} did not return valid JSON.") from exc
    if payload_json.get("code") != 200:
        message = payload_json.get("msg") or payload_json.get("message")
        raise RuntimeError(f"{url} returned error code {payload_json.get('code')}: {message}")
    data = payload_json.get("data")
    if data is None:
        raise RuntimeError(f"{url} returned no data field.")
    return data


def run_suno_cover(
    *,
    task_id: str,
    poll_interval_s: float = 10.0,
    timeout_s: int = 900,
    log: bool = True,
) -> tuple[torch.Tensor, torch.Tensor, str]:
    """Generate personalized cover images for a completed Suno music taskId."""
    task_id = (task_id or "").strip()
    if not task_id:
        raise RuntimeError("task_id is required for Suno cover generation.")
    api_key = _load_api_key()
    payload = {
        "taskId": task_id,
        "callBackUrl": "https://example.com/kie-suno-cover-callback",
    }
    create = _post_json(COVER_GENERATE_URL, api_key, payload)
    cover_task_id = (create.get("data") or {}).get("taskId")
    if not cover_task_id:
        # 400 may return existing taskId in some implementations; try parent task
        raise RuntimeError("cover generate did not return a taskId.")
    _log(log, f"Suno cover task created: {cover_task_id} (parent={task_id})")

    start = time.time()
    while True:
        if time.time() - start > timeout_s:
            raise RuntimeError(f"Cover task {cover_task_id} timed out after {timeout_s}s.")
        data = _get_json(COVER_RECORD_URL, api_key, {"taskId": cover_task_id})
        flag = data.get("successFlag")
        # 0 pending, 1 success, 2 generating, 3 failed
        if flag == 1 or str(data.get("status") or "").upper() == "SUCCESS":
            response = data.get("response") or {}
            images = response.get("images") or []
            if not images:
                raise RuntimeError("Cover completed without images.")
            img1 = _image_bytes_to_tensor(_download_image(images[0]))
            img2 = _image_bytes_to_tensor(_download_image(images[1 if len(images) > 1 else 0]))
            return img1, img2, _format_record_for_output(data)
        if flag == 3 or str(data.get("status") or "").upper() in {
            "CREATE_TASK_FAILED",
            "GENERATE_COVER_FAILED",
            "FAILED",
            "ERROR",
        }:
            raise RuntimeError(f"Cover task failed: {data.get('errorMessage') or data}")
        time.sleep(poll_interval_s)


def _download_audio_comfy(url: str, name: str = "stem.mp3") -> dict:
    try:
        response = requests.get(url, timeout=180)
    except requests.RequestException as exc:
        raise RuntimeError(f"Failed to download audio: {exc}") from exc
    if response.status_code != 200:
        raise RuntimeError(f"Failed to download audio (HTTP {response.status_code}).")
    audio_output = _audio_bytes_to_comfy_audio(response.content, name)
    try:
        import torch as _torch
        waveform = audio_output.get("waveform")
        if not isinstance(waveform, _torch.Tensor):
            waveform = _torch.as_tensor(waveform)
        if waveform.ndim == 1:
            waveform = waveform.unsqueeze(0)
        if waveform.ndim == 2:
            waveform = waveform.unsqueeze(0)
        audio_output["waveform"] = waveform
    except Exception as exc:
        raise RuntimeError(f"Failed to normalize audio waveform: {exc}") from exc
    return audio_output


def run_suno_separate_vocals(
    *,
    task_id: str = "",
    audio_id: str = "",
    audio_url: str = "",
    separation_type: str = "separate_vocal",
    stem_name: str = "",
    poll_interval_s: float = 10.0,
    timeout_s: int = 1200,
    log: bool = True,
) -> tuple[dict, dict, str]:
    """Separate vocals/instrumental (or stems). Returns vocal, instrumental, record JSON.

    For split_stem, instrumental may be empty and vocal may hold the first stem;
    full URLs remain in record JSON.
    """
    separation_type = separation_type or "separate_vocal"
    if separation_type not in {"separate_vocal", "split_stem", "split_stem_advanced"}:
        raise RuntimeError("Invalid separation type.")
    api_key = _load_api_key()
    payload: dict[str, Any] = {
        "type": separation_type,
        "callBackUrl": "https://example.com/kie-suno-vocal-callback",
    }
    # API docs require stemName in schema but only advanced needs it meaningfully
    if stem_name:
        payload["stemName"] = stem_name
    elif separation_type == "split_stem_advanced":
        raise RuntimeError("stemName is required for split_stem_advanced.")
    else:
        payload["stemName"] = "Lead Vocal"

    task_id = (task_id or "").strip()
    audio_id = (audio_id or "").strip()
    audio_url = (audio_url or "").strip()
    if audio_url:
        payload["audioUrl"] = audio_url
        if audio_id:
            payload["audioId"] = audio_id
    elif task_id and audio_id:
        payload["taskId"] = task_id
        payload["audioId"] = audio_id
    else:
        raise RuntimeError("Provide taskId+audioId, or audioUrl (optional audioId).")

    create = _post_json(VOCAL_GENERATE_URL, api_key, payload)
    sep_task_id = (create.get("data") or {}).get("taskId")
    if not sep_task_id:
        raise RuntimeError("vocal-removal generate did not return a taskId.")
    _log(log, f"Suno vocal-separation task created: {sep_task_id} type={separation_type}")

    start = time.time()
    while True:
        if time.time() - start > timeout_s:
            raise RuntimeError(f"Vocal separation timed out after {timeout_s}s.")
        data = _get_json(VOCAL_RECORD_URL, api_key, {"taskId": sep_task_id})
        status = str(data.get("status") or data.get("state") or "").upper()
        # some payloads use successFlag
        flag = data.get("successFlag")
        if status == "SUCCESS" or flag == 1:
            response = data.get("response") or {}
            vocal_url = response.get("vocalUrl") or response.get("vocal_url") or ""
            instrumental_url = (
                response.get("instrumentalUrl")
                or response.get("instrumental_url")
                or ""
            )
            # split_stem may only populate originData
            if not vocal_url and isinstance(response.get("originData"), list):
                for item in response["originData"]:
                    if not isinstance(item, dict):
                        continue
                    name = str(item.get("stem_type_group_name") or "").lower()
                    url = item.get("audio_url") or item.get("audioUrl") or ""
                    if "vocal" in name and url and not vocal_url:
                        vocal_url = url
                    if "instrument" in name and url and not instrumental_url:
                        instrumental_url = url
                if not vocal_url:
                    # first stem as vocal, second as instrumental fallback
                    urls = [
                        (i.get("audio_url") or i.get("audioUrl"))
                        for i in response["originData"]
                        if isinstance(i, dict)
                    ]
                    urls = [u for u in urls if u]
                    if urls:
                        vocal_url = urls[0]
                        instrumental_url = urls[1] if len(urls) > 1 else urls[0]
            if not vocal_url:
                raise RuntimeError(f"Separation completed without vocal URL: {response}")
            if not instrumental_url:
                instrumental_url = vocal_url
            vocal = _download_audio_comfy(vocal_url, "vocal.mp3")
            instrumental = _download_audio_comfy(instrumental_url, "instrumental.mp3")
            return vocal, instrumental, _format_record_for_output(data)
        if status in {
            "CREATE_TASK_FAILED",
            "GENERATE_AUDIO_FAILED",
            "CALLBACK_EXCEPTION",
            "FAILED",
            "ERROR",
        } or flag == 3:
            raise RuntimeError(f"Vocal separation failed: {data}")
        time.sleep(poll_interval_s)



MIDI_GENERATE_URL = "https://api.kie.ai/api/v1/midi/generate"
MIDI_RECORD_URL = "https://api.kie.ai/api/v1/midi/record-info"
PERSONA_GENERATE_URL = "https://api.kie.ai/api/v1/generate/generate-persona"


def run_suno_midi(
    *,
    task_id: str,
    audio_id: str = "",
    poll_interval_s: float = 10.0,
    timeout_s: int = 1200,
    log: bool = True,
) -> tuple[str, str]:
    """Generate MIDI from a completed vocal-separation task. Returns (midi_json, record_json)."""
    task_id = (task_id or "").strip()
    if not task_id:
        raise RuntimeError("task_id from vocal separation is required for MIDI generation.")
    api_key = _load_api_key()
    payload: dict[str, Any] = {
        "taskId": task_id,
        "callBackUrl": "https://example.com/kie-suno-midi-callback",
    }
    if (audio_id or "").strip():
        payload["audioId"] = audio_id.strip()
    create = _post_json(MIDI_GENERATE_URL, api_key, payload)
    midi_task_id = (create.get("data") or {}).get("taskId")
    if not midi_task_id:
        raise RuntimeError("MIDI generate did not return a taskId.")
    _log(log, f"Suno MIDI task created: {midi_task_id} (sep={task_id})")

    start = time.time()
    while True:
        if time.time() - start > timeout_s:
            raise RuntimeError(f"MIDI task timed out after {timeout_s}s.")
        data = _get_json(MIDI_RECORD_URL, api_key, {"taskId": midi_task_id})
        flag = data.get("successFlag")
        # 0 pending, 1 success, 2 create failed, 3 gen failed
        if flag == 1:
            midi_data = data.get("midiData") or {}
            return json.dumps(midi_data, ensure_ascii=False, indent=2), _format_record_for_output(data)
        if flag in (2, 3):
            raise RuntimeError(
                f"MIDI task failed: {data.get('errorMessage') or data.get('errorCode') or data}"
            )
        time.sleep(poll_interval_s)


def run_suno_persona(
    *,
    task_id: str,
    audio_id: str,
    name: str,
    description: str,
    vocal_start: float = 0.0,
    vocal_end: float = 30.0,
    style: str = "",
    log: bool = True,
) -> tuple[str, str]:
    """Create a Suno Persona from completed music. Returns (persona_id, record_json)."""
    task_id = (task_id or "").strip()
    audio_id = (audio_id or "").strip()
    name = (name or "").strip()
    description = (description or "").strip()
    if not task_id or not audio_id or not name or not description:
        raise RuntimeError("task_id, audio_id, name, and description are required.")
    api_key = _load_api_key()
    payload: dict[str, Any] = {
        "taskId": task_id,
        "audioId": audio_id,
        "name": name,
        "description": description,
        "vocalStart": float(vocal_start),
        "vocalEnd": float(vocal_end),
    }
    if (style or "").strip():
        payload["style"] = style.strip()
    result = _post_json(PERSONA_GENERATE_URL, api_key, payload)
    data = result.get("data") or {}
    persona_id = data.get("personaId") or data.get("persona_id") or ""
    if not persona_id:
        raise RuntimeError(f"Persona generate returned no personaId: {result}")
    _log(log, f"Suno Persona created: {persona_id} ({name})")
    return str(persona_id), _format_record_for_output(data if data else result)



MASHUP_URL = "https://api.kie.ai/api/v1/generate/mashup"
ADD_VOCALS_URL = "https://api.kie.ai/api/v1/generate/add-vocals"
LYRICS_URL = "https://api.kie.ai/api/v1/lyrics"
LYRICS_RECORD_URL = "https://api.kie.ai/api/v1/lyrics/record-info"


def _finish_dual_audio_from_record(record: dict[str, Any], *, log: bool) -> tuple:
    """Download dual audio + covers from a completed music record."""
    audio_urls = _extract_audio_urls(record)
    if len(audio_urls) < 1:
        raise RuntimeError("No audio_url in record-info response.")
    if len(audio_urls) < 2:
        audio_urls = [audio_urls[0], audio_urls[0]]
    try:
        response_1 = requests.get(audio_urls[0], timeout=180)
        response_2 = requests.get(audio_urls[1], timeout=180)
    except requests.RequestException as exc:
        raise RuntimeError(f"Failed to download audio: {exc}") from exc
    if response_1.status_code != 200 or response_2.status_code != 200:
        raise RuntimeError("Failed to download audio files.")
    audio_output_1 = _audio_bytes_to_comfy_audio(response_1.content, "audio_1.mp3")
    audio_output_2 = _audio_bytes_to_comfy_audio(response_2.content, "audio_2.mp3")
    try:
        import torch as _torch
        for audio_output in (audio_output_1, audio_output_2):
            waveform = audio_output.get("waveform")
            if not isinstance(waveform, _torch.Tensor):
                waveform = _torch.as_tensor(waveform)
            if waveform.ndim == 1:
                waveform = waveform.unsqueeze(0)
            if waveform.ndim == 2:
                waveform = waveform.unsqueeze(0)
            audio_output["waveform"] = waveform
    except Exception as exc:
        raise RuntimeError(f"Failed to normalize audio waveform: {exc}") from exc

    image_urls = _extract_image_urls(record)
    if len(image_urls) < 1:
        blank = torch.zeros((1, 64, 64, 3), dtype=torch.float32)
        image_tensor_1 = blank
        image_tensor_2 = blank.clone()
    else:
        if len(image_urls) < 2:
            image_urls = [image_urls[0], image_urls[0]]
        image_tensor_1 = _image_bytes_to_tensor(_download_image(image_urls[0]))
        image_tensor_2 = _image_bytes_to_tensor(_download_image(image_urls[1]))
    return audio_output_1, audio_output_2, _format_record_for_output(record), image_tensor_1, image_tensor_2


def run_suno_mashup(
    *,
    upload_url_1: str,
    upload_url_2: str,
    model: str = "V5",
    custom_mode: bool = False,
    instrumental: bool = False,
    prompt: str = "",
    style: str = "",
    title: str = "",
    vocal_gender: str | None = None,
    poll_interval_s: float = 30.0,
    timeout_s: int = 1800,
    log: bool = True,
) -> tuple:
    """Mashup exactly 2 audio URLs into a new dual-track generation."""
    if model not in MODEL_OPTIONS:
        raise RuntimeError("Invalid model.")
    u1 = (upload_url_1 or "").strip()
    u2 = (upload_url_2 or "").strip()
    if not u1 or not u2:
        raise RuntimeError("upload_url_1 and upload_url_2 are required.")
    api_key = _load_api_key()
    payload: dict[str, Any] = {
        "uploadUrlList": [u1, u2],
        "customMode": bool(custom_mode),
        "instrumental": bool(instrumental),
        "model": model,
        "callBackUrl": "https://example.com/kie-suno-mashup-callback",
        "style": (style or "").strip() or "Pop",
        "title": (title or "").strip() or "Mashup",
    }
    if custom_mode:
        if not instrumental and not (prompt or "").strip():
            raise RuntimeError("prompt required in customMode when instrumental is false.")
        if prompt:
            payload["prompt"] = prompt.strip()
        if vocal_gender in ("m", "f"):
            payload["vocalGender"] = vocal_gender
    else:
        if not (prompt or "").strip():
            raise RuntimeError("prompt is required when customMode is false.")
        payload["prompt"] = prompt.strip()
    create = _post_json(MASHUP_URL, api_key, payload)
    task_id = (create.get("data") or {}).get("taskId")
    if not task_id:
        raise RuntimeError("mashup did not return taskId.")
    _log(log, f"Suno mashup task created: {task_id}")
    record = _poll_music_until_complete(
        api_key, task_id, poll_interval_s=poll_interval_s, timeout_s=timeout_s, log=log
    )
    return _finish_dual_audio_from_record(record, log=log)


def run_suno_add_vocals(
    *,
    upload_url: str,
    prompt: str,
    title: str,
    style: str,
    negative_tags: str = "",
    model: str = "V5",
    vocal_gender: str | None = None,
    style_weight: float | None = None,
    weirdness_constraint: float | None = None,
    audio_weight: float | None = None,
    poll_interval_s: float = 30.0,
    timeout_s: int = 1800,
    log: bool = True,
) -> tuple:
    """Add vocals to an uploaded instrumental/audio URL."""
    if model not in {"V4_5PLUS", "V5", "V5_5"}:
        raise RuntimeError("add-vocals model must be V4_5PLUS, V5, or V5_5.")
    upload_url = (upload_url or "").strip()
    prompt = (prompt or "").strip()
    title = (title or "").strip()
    style = (style or "").strip()
    if not upload_url or not prompt or not title or not style:
        raise RuntimeError("upload_url, prompt, title, and style are required.")
    api_key = _load_api_key()
    payload: dict[str, Any] = {
        "uploadUrl": upload_url,
        "prompt": prompt,
        "title": title,
        "style": style,
        "negativeTags": (negative_tags or "").strip() or " ",
        "model": model,
        "callBackUrl": "https://example.com/kie-suno-add-vocals-callback",
    }
    if vocal_gender in ("m", "f"):
        payload["vocalGender"] = vocal_gender
    if style_weight is not None:
        payload["styleWeight"] = float(style_weight)
    if weirdness_constraint is not None:
        payload["weirdnessConstraint"] = float(weirdness_constraint)
    if audio_weight is not None:
        payload["audioWeight"] = float(audio_weight)
    create = _post_json(ADD_VOCALS_URL, api_key, payload)
    task_id = (create.get("data") or {}).get("taskId")
    if not task_id:
        raise RuntimeError("add-vocals did not return taskId.")
    _log(log, f"Suno add-vocals task created: {task_id}")
    record = _poll_music_until_complete(
        api_key, task_id, poll_interval_s=poll_interval_s, timeout_s=timeout_s, log=log
    )
    return _finish_dual_audio_from_record(record, log=log)


def run_suno_lyrics(
    *,
    prompt: str,
    poll_interval_s: float = 5.0,
    timeout_s: int = 600,
    log: bool = True,
) -> tuple[str, str, str]:
    """Generate lyric variations. Returns (lyrics_1, lyrics_2, record_json)."""
    prompt = (prompt or "").strip()
    if not prompt:
        raise RuntimeError("prompt is required for lyrics generation.")
    if len(prompt) > 200:
        raise RuntimeError("lyrics prompt max is 200 characters.")
    api_key = _load_api_key()
    payload = {
        "prompt": prompt,
        "callBackUrl": "https://example.com/kie-suno-lyrics-callback",
    }
    create = _post_json(LYRICS_URL, api_key, payload)
    task_id = (create.get("data") or {}).get("taskId")
    if not task_id:
        raise RuntimeError("lyrics did not return taskId.")
    _log(log, f"Suno lyrics task created: {task_id}")
    start = time.time()
    while True:
        if time.time() - start > timeout_s:
            raise RuntimeError(f"Lyrics task timed out after {timeout_s}s.")
        data = _get_json(LYRICS_RECORD_URL, api_key, {"taskId": task_id})
        status = str(data.get("status") or "").upper()
        if status == "SUCCESS":
            response = data.get("response") or {}
            items = response.get("data") or []
            texts: list[str] = []
            for item in items:
                if not isinstance(item, dict):
                    continue
                title = item.get("title") or ""
                text = item.get("text") or ""
                if text:
                    texts.append(f"# {title}\n{text}" if title else text)
            if not texts:
                raise RuntimeError("Lyrics completed with empty content.")
            l1 = texts[0]
            l2 = texts[1] if len(texts) > 1 else texts[0]
            return l1, l2, _format_record_for_output(data)
        if status in {
            "CREATE_TASK_FAILED",
            "GENERATE_LYRICS_FAILED",
            "CALLBACK_EXCEPTION",
            "SENSITIVE_WORD_ERROR",
            "FAILED",
            "ERROR",
        }:
            raise RuntimeError(f"Lyrics failed: {data.get('errorMessage') or data}")
        time.sleep(poll_interval_s)



WAV_GENERATE_URL = "https://api.kie.ai/api/v1/wav/generate"
WAV_RECORD_URL = "https://api.kie.ai/api/v1/wav/record-info"
MP4_GENERATE_URL = "https://api.kie.ai/api/v1/mp4/generate"
MP4_RECORD_URL = "https://api.kie.ai/api/v1/mp4/record-info"
UPLOAD_COVER_URL = "https://api.kie.ai/api/v1/generate/upload-cover"


def run_suno_to_wav(
    *,
    task_id: str,
    audio_id: str,
    poll_interval_s: float = 5.0,
    timeout_s: int = 900,
    log: bool = True,
) -> tuple[dict, str, str]:
    """Convert a generated track to WAV. Returns (AUDIO, wav_url, record_json)."""
    task_id = (task_id or "").strip()
    audio_id = (audio_id or "").strip()
    if not task_id or not audio_id:
        raise RuntimeError("task_id and audio_id are required for WAV conversion.")
    api_key = _load_api_key()
    payload = {
        "taskId": task_id,
        "audioId": audio_id,
        "callBackUrl": "https://example.com/kie-suno-wav-callback",
    }
    create = _post_json(WAV_GENERATE_URL, api_key, payload)
    wav_task = (create.get("data") or {}).get("taskId")
    if not wav_task:
        raise RuntimeError("WAV generate did not return taskId.")
    _log(log, f"Suno WAV task created: {wav_task}")
    start = time.time()
    while True:
        if time.time() - start > timeout_s:
            raise RuntimeError(f"WAV conversion timed out after {timeout_s}s.")
        data = _get_json(WAV_RECORD_URL, api_key, {"taskId": wav_task})
        # successFlag or status or nested response
        flag = str(data.get("successFlag") or data.get("status") or data.get("state") or "").upper()
        response = data.get("response") or {}
        wav_url = (
            response.get("audioWavUrl")
            or response.get("audio_wav_url")
            or data.get("audioWavUrl")
            or data.get("audio_wav_url")
            or ""
        )
        if flag in {"SUCCESS", "COMPLETE", "COMPLETED", "1"} or (wav_url and flag not in {"PENDING", "0", ""}):
            if not wav_url:
                if flag in {"SUCCESS", "COMPLETE", "COMPLETED", "1"}:
                    raise RuntimeError(f"WAV complete without URL: {data}")
            else:
                audio = _download_audio_comfy(wav_url, "track.wav")
                return audio, wav_url, _format_record_for_output(data)
        if flag in {
            "CREATE_TASK_FAILED",
            "GENERATE_WAV_FAILED",
            "CALLBACK_EXCEPTION",
            "FAILED",
            "ERROR",
            "2",
            "3",
        }:
            raise RuntimeError(f"WAV conversion failed: {data}")
        time.sleep(poll_interval_s)


def run_suno_music_video(
    *,
    task_id: str,
    audio_id: str,
    author: str = "",
    domain_name: str = "",
    poll_interval_s: float = 10.0,
    timeout_s: int = 1800,
    log: bool = True,
) -> tuple[str, str, str]:
    """Create a visualized music video. Returns (video_url, video_path_or_empty, record_json)."""
    task_id = (task_id or "").strip()
    audio_id = (audio_id or "").strip()
    if not task_id or not audio_id:
        raise RuntimeError("task_id and audio_id are required for music video.")
    api_key = _load_api_key()
    payload: dict[str, Any] = {
        "taskId": task_id,
        "audioId": audio_id,
        "callBackUrl": "https://example.com/kie-suno-mp4-callback",
    }
    if (author or "").strip():
        payload["author"] = author.strip()[:50]
    if (domain_name or "").strip():
        payload["domainName"] = domain_name.strip()[:50]
    create = _post_json(MP4_GENERATE_URL, api_key, payload)
    mp4_task = (create.get("data") or {}).get("taskId")
    if not mp4_task:
        raise RuntimeError("MP4 generate did not return taskId.")
    _log(log, f"Suno music-video task created: {mp4_task}")
    start = time.time()
    while True:
        if time.time() - start > timeout_s:
            raise RuntimeError(f"Music video timed out after {timeout_s}s.")
        data = _get_json(MP4_RECORD_URL, api_key, {"taskId": mp4_task})
        flag = str(data.get("successFlag") or data.get("status") or data.get("state") or "").upper()
        response = data.get("response") or {}
        video_url = (
            response.get("videoUrl")
            or response.get("video_url")
            or data.get("videoUrl")
            or data.get("video_url")
            or ""
        )
        if video_url and flag in {"SUCCESS", "COMPLETE", "COMPLETED", "1", ""}:
            try:
                r = requests.get(video_url, timeout=300)
                if r.status_code == 200:
                    import tempfile
                    from pathlib import Path as _P
                    td = _P(tempfile.gettempdir()) / "kie_suno_mp4"
                    td.mkdir(parents=True, exist_ok=True)
                    out = td / f"{mp4_task}.mp4"
                    out.write_bytes(r.content)
                    return video_url, str(out), _format_record_for_output(data)
            except Exception as exc:
                _log(log, f"Video download warning: {exc}")
                return video_url, "", _format_record_for_output(data)
        if flag in {
            "CREATE_TASK_FAILED",
            "GENERATE_MP4_FAILED",
            "FAILED",
            "ERROR",
            "2",
            "3",
        }:
            raise RuntimeError(f"Music video failed: {data}")
        if video_url and flag == "SUCCESS":
            return video_url, "", _format_record_for_output(data)
        time.sleep(poll_interval_s)


def run_suno_upload_cover(
    *,
    upload_url: str,
    model: str = "V5",
    custom_mode: bool = False,
    instrumental: bool = False,
    prompt: str = "",
    style: str = "",
    title: str = "",
    negative_tags: str = "",
    persona_id: str = "",
    vocal_gender: str | None = None,
    poll_interval_s: float = 30.0,
    timeout_s: int = 1800,
    log: bool = True,
) -> tuple:
    """Cover/transform an uploaded audio URL into a new dual-track style."""
    if model not in MODEL_OPTIONS:
        raise RuntimeError("Invalid model.")
    upload_url = (upload_url or "").strip()
    if not upload_url:
        raise RuntimeError("upload_url is required.")
    api_key = _load_api_key()
    payload: dict[str, Any] = {
        "uploadUrl": upload_url,
        "customMode": bool(custom_mode),
        "instrumental": bool(instrumental),
        "model": model,
        "callBackUrl": "https://example.com/kie-suno-upload-cover-callback",
        "prompt": (prompt or "").strip() or " ",
    }
    if custom_mode:
        payload["style"] = (style or "").strip() or "Pop"
        payload["title"] = (title or "").strip() or "Cover"
        if not instrumental and not (prompt or "").strip():
            raise RuntimeError("prompt required in customMode when instrumental is false.")
        if prompt:
            payload["prompt"] = prompt.strip()
        if persona_id.strip():
            payload["personaId"] = persona_id.strip()
        if vocal_gender in ("m", "f"):
            payload["vocalGender"] = vocal_gender
    else:
        if not (prompt or "").strip():
            raise RuntimeError("prompt is required when customMode is false.")
        payload["prompt"] = prompt.strip()
    if negative_tags.strip():
        payload["negativeTags"] = negative_tags.strip()
    create = _post_json(UPLOAD_COVER_URL, api_key, payload)
    task_id = (create.get("data") or {}).get("taskId")
    if not task_id:
        raise RuntimeError("upload-cover did not return taskId.")
    _log(log, f"Suno upload-cover task created: {task_id}")
    record = _poll_music_until_complete(
        api_key, task_id, poll_interval_s=poll_interval_s, timeout_s=timeout_s, log=log
    )
    return _finish_dual_audio_from_record(record, log=log)



REPLACE_SECTION_URL = "https://api.kie.ai/api/v1/generate/replace-section"
UPLOAD_EXTEND_URL = "https://api.kie.ai/api/v1/generate/upload-extend"
ADD_INSTRUMENTAL_URL = "https://api.kie.ai/api/v1/generate/add-instrumental"


def run_suno_replace_section(
    *,
    prompt: str,
    tags: str,
    title: str,
    infill_start_s: float,
    infill_end_s: float,
    full_lyrics: str,
    task_id: str = "",
    audio_id: str = "",
    upload_url: str = "",
    model: str = "V5",
    negative_tags: str = "",
    poll_interval_s: float = 30.0,
    timeout_s: int = 1800,
    log: bool = True,
) -> tuple:
    """Replace a time segment in existing music (taskId+audioId or uploadUrl)."""
    prompt = (prompt or "").strip()
    tags = (tags or "").strip()
    title = (title or "").strip()
    full_lyrics = (full_lyrics or "").strip()
    if not prompt or not tags or not title or not full_lyrics:
        raise RuntimeError("prompt, tags, title, and full_lyrics are required.")
    start = float(infill_start_s)
    end = float(infill_end_s)
    if end <= start:
        raise RuntimeError("infill_end_s must be greater than infill_start_s.")
    dur = end - start
    if dur < 6 or dur > 60:
        raise RuntimeError("Replacement window must be between 6 and 60 seconds.")
    api_key = _load_api_key()
    payload: dict[str, Any] = {
        "prompt": prompt,
        "tags": tags,
        "title": title,
        "infillStartS": round(start, 2),
        "infillEndS": round(end, 2),
        "fullLyrics": full_lyrics,
        "callBackUrl": "https://example.com/kie-suno-replace-callback",
    }
    if (negative_tags or "").strip():
        payload["negativeTags"] = negative_tags.strip()
    tid = (task_id or "").strip()
    aid = (audio_id or "").strip()
    uurl = (upload_url or "").strip()
    if tid and aid:
        payload["taskId"] = tid
        payload["audioId"] = aid
    elif uurl:
        payload["uploadUrl"] = uurl
        if model not in MODEL_OPTIONS:
            raise RuntimeError("Invalid model for uploadUrl replace-section.")
        payload["model"] = model
    else:
        raise RuntimeError("Provide taskId+audioId, or uploadUrl(+model).")
    create = _post_json(REPLACE_SECTION_URL, api_key, payload)
    new_task = (create.get("data") or {}).get("taskId")
    if not new_task:
        raise RuntimeError("replace-section did not return taskId.")
    _log(log, f"Suno replace-section task created: {new_task}")
    record = _poll_music_until_complete(
        api_key, new_task, poll_interval_s=poll_interval_s, timeout_s=timeout_s, log=log
    )
    return _finish_dual_audio_from_record(record, log=log)


def run_suno_upload_extend(
    *,
    upload_url: str,
    model: str = "V5",
    default_param_flag: bool = False,
    continue_at: float = 60.0,
    instrumental: bool = False,
    prompt: str = "",
    style: str = "",
    title: str = "",
    negative_tags: str = "",
    persona_id: str = "",
    poll_interval_s: float = 30.0,
    timeout_s: int = 1800,
    log: bool = True,
) -> tuple:
    """Extend an uploaded audio URL."""
    upload_url = (upload_url or "").strip()
    if not upload_url:
        raise RuntimeError("upload_url is required.")
    if model not in MODEL_OPTIONS:
        raise RuntimeError("Invalid model.")
    api_key = _load_api_key()
    payload: dict[str, Any] = {
        "uploadUrl": upload_url,
        "defaultParamFlag": bool(default_param_flag),
        "continueAt": float(continue_at),
        "model": model,
        "instrumental": bool(instrumental),
        "callBackUrl": "https://example.com/kie-suno-upload-extend-callback",
    }
    if default_param_flag:
        if float(continue_at) <= 0:
            raise RuntimeError("continue_at must be > 0 when defaultParamFlag is true.")
        payload["style"] = (style or "").strip() or "Pop"
        payload["title"] = (title or "").strip() or "Extended"
        if not instrumental and (prompt or "").strip():
            payload["prompt"] = prompt.strip()
        if persona_id.strip():
            payload["personaId"] = persona_id.strip()
    else:
        if (prompt or "").strip():
            payload["prompt"] = prompt.strip()
    if negative_tags.strip():
        payload["negativeTags"] = negative_tags.strip()
    create = _post_json(UPLOAD_EXTEND_URL, api_key, payload)
    task_id = (create.get("data") or {}).get("taskId")
    if not task_id:
        raise RuntimeError("upload-extend did not return taskId.")
    _log(log, f"Suno upload-extend task created: {task_id}")
    record = _poll_music_until_complete(
        api_key, task_id, poll_interval_s=poll_interval_s, timeout_s=timeout_s, log=log
    )
    return _finish_dual_audio_from_record(record, log=log)


def run_suno_add_instrumental(
    *,
    upload_url: str,
    title: str,
    tags: str,
    negative_tags: str = "",
    model: str = "V5",
    vocal_gender: str | None = None,
    style_weight: float | None = None,
    weirdness_constraint: float | None = None,
    audio_weight: float | None = None,
    poll_interval_s: float = 30.0,
    timeout_s: int = 1800,
    log: bool = True,
) -> tuple:
    """Add instrumental accompaniment to uploaded audio."""
    if model not in {"V4_5PLUS", "V5", "V5_5"}:
        raise RuntimeError("add-instrumental model must be V4_5PLUS, V5, or V5_5.")
    upload_url = (upload_url or "").strip()
    title = (title or "").strip()
    tags = (tags or "").strip()
    if not upload_url or not title or not tags:
        raise RuntimeError("upload_url, title, and tags are required.")
    api_key = _load_api_key()
    payload: dict[str, Any] = {
        "uploadUrl": upload_url,
        "title": title,
        "tags": tags,
        "negativeTags": (negative_tags or "").strip() or " ",
        "model": model,
        "callBackUrl": "https://example.com/kie-suno-add-instrumental-callback",
    }
    if vocal_gender in ("m", "f"):
        payload["vocalGender"] = vocal_gender
    if style_weight is not None:
        payload["styleWeight"] = float(style_weight)
    if weirdness_constraint is not None:
        payload["weirdnessConstraint"] = float(weirdness_constraint)
    if audio_weight is not None:
        payload["audioWeight"] = float(audio_weight)
    create = _post_json(ADD_INSTRUMENTAL_URL, api_key, payload)
    task_id = (create.get("data") or {}).get("taskId")
    if not task_id:
        raise RuntimeError("add-instrumental did not return taskId.")
    _log(log, f"Suno add-instrumental task created: {task_id}")
    record = _poll_music_until_complete(
        api_key, task_id, poll_interval_s=poll_interval_s, timeout_s=timeout_s, log=log
    )
    return _finish_dual_audio_from_record(record, log=log)
