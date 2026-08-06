"""Generic KIE createTask runners for market image/video models.

Most KIE market models share the same lifecycle:
  createTask(model, input) -> poll recordInfo -> download resultUrls
"""
from __future__ import annotations

import time
import requests
from typing import Any, Callable

import torch

from .auth import _load_api_key
from .credits import _log_remaining_credits
from .http import TransientKieError
from .images import _download_image, _image_bytes_to_tensor, _stack_image_tensors
from .jobs import DEFAULT_TIMEOUT_S, _create_task, _poll_task_until_complete
from .log import _log
from .results import _extract_result_urls
from .upload import (
    _image_tensor_to_png_bytes,
    _truncate_url,
    _upload_audio,
    _upload_image,
    _upload_video,
)
from .validation import _validate_image_tensor_batch, _validate_prompt
from .video import _coerce_video_to_mp4_bytes, _download_video, _video_bytes_to_comfy_video
from .audio import _audio_bytes_to_comfy_audio, _coerce_audio_to_wav_bytes


def _upload_image_batch(
    api_key: str,
    images: torch.Tensor | None,
    *,
    max_count: int,
    log: bool,
    field_label: str = "image",
) -> list[str]:
    if images is None:
        return []
    batch = _validate_image_tensor_batch(images)
    total = batch.shape[0]
    if total > max_count:
        _log(log, f"More than {max_count} {field_label}s provided ({total}); using first {max_count}.")
    urls: list[str] = []
    n = min(total, max_count)
    if n:
        _log(log, f"Uploading {n} {field_label}(s)...")
    for i in range(n):
        url = _upload_image(api_key, _image_tensor_to_png_bytes(batch[i]))
        urls.append(url)
        _log(log, f"{field_label.title()} {i + 1} upload success: {_truncate_url(url)}")
    return urls


def run_kie_image_job(
    *,
    model: str,
    prompt: str,
    input_fields: dict[str, Any],
    images: torch.Tensor | None = None,
    image_field: str = "image_input",
    max_images: int = 14,
    prompt_max_length: int = 5000,
    log: bool = True,
    poll_interval_s: float = 2.0,
    timeout_s: int = DEFAULT_TIMEOUT_S,
    retry_on_fail: bool = True,
    max_retries: int = 2,
    retry_backoff_s: float = 3.0,
    label: str | None = None,
) -> torch.Tensor:
    """Run a KIE image generation/edit job and return a ComfyUI IMAGE batch."""
    _validate_prompt(prompt, max_length=prompt_max_length)
    tag = label or model
    attempts = max(max_retries + 1 if retry_on_fail else 1, 1)
    backoff = max(retry_backoff_s, 0.0)

    for attempt in range(1, attempts + 1):
        start = time.time()
        try:
            api_key = _load_api_key()
            payload_input = dict(input_fields)
            payload_input["prompt"] = prompt
            urls = _upload_image_batch(
                api_key, images, max_count=max_images, log=log
            )
            if urls:
                payload_input[image_field] = urls
            elif image_field not in payload_input:
                # many endpoints want an empty list when no images
                pass

            payload = {"model": model, "input": payload_input}
            _log(log, f"Creating {tag} task...")
            task_id, create_text = _create_task(api_key, payload)
            _log(log, f"createTask response (elapsed={time.time() - start:.1f}s): {create_text}")
            _log(log, f"Task created with ID {task_id}. Polling...")

            record = _poll_task_until_complete(
                api_key, task_id, poll_interval_s, timeout_s, log, start
            )
            result_urls = _extract_result_urls(record)
            _log(log, f"{tag} complete with {len(result_urls)} image URL(s).")
            tensors = []
            for u in result_urls:
                tensors.append(_image_bytes_to_tensor(_download_image(u)))
            out = _stack_image_tensors(tensors)
            _log_remaining_credits(log, record, api_key, _log)
            return out
        except TransientKieError:
            if attempt >= attempts:
                raise
            _log(log, f"Transient error on {tag}; retry {attempt}/{attempts} after {backoff}s")
            time.sleep(backoff)
    raise RuntimeError(f"{tag} failed after retries.")


def run_kie_video_job(
    *,
    model: str,
    prompt: str,
    input_fields: dict[str, Any],
    first_frame: torch.Tensor | None = None,
    last_frame: torch.Tensor | None = None,
    reference_images: torch.Tensor | None = None,
    reference_video: Any | None = None,
    reference_audio: Any | None = None,
    first_frame_field: str = "first_frame_url",
    last_frame_field: str = "last_frame_url",
    reference_images_field: str = "image_urls",
    reference_video_field: str = "video_urls",
    reference_audio_field: str = "audio_urls",
    max_ref_images: int = 9,
    prompt_max_length: int = 7000,
    require_prompt: bool = True,
    log: bool = True,
    poll_interval_s: float = 5.0,
    timeout_s: int = DEFAULT_TIMEOUT_S,
    retry_on_fail: bool = True,
    max_retries: int = 1,
    retry_backoff_s: float = 5.0,
    label: str | None = None,
) -> Any:
    """Run a KIE video job and return a ComfyUI VIDEO object."""
    if require_prompt or prompt.strip():
        _validate_prompt(prompt, max_length=prompt_max_length)
    tag = label or model
    attempts = max(max_retries + 1 if retry_on_fail else 1, 1)
    backoff = max(retry_backoff_s, 0.0)

    for attempt in range(1, attempts + 1):
        start = time.time()
        try:
            api_key = _load_api_key()
            payload_input = dict(input_fields)
            if prompt.strip():
                payload_input["prompt"] = prompt

            if first_frame is not None:
                batch = _validate_image_tensor_batch(first_frame)
                _log(log, f"Uploading first frame for {tag}...")
                payload_input[first_frame_field] = _upload_image(
                    api_key, _image_tensor_to_png_bytes(batch[0])
                )
            if last_frame is not None:
                batch = _validate_image_tensor_batch(last_frame)
                _log(log, f"Uploading last frame for {tag}...")
                payload_input[last_frame_field] = _upload_image(
                    api_key, _image_tensor_to_png_bytes(batch[0])
                )
            if reference_images is not None:
                urls = _upload_image_batch(
                    api_key, reference_images, max_count=max_ref_images, log=log, field_label="reference image"
                )
                if urls:
                    payload_input[reference_images_field] = urls
            if reference_video is not None:
                _log(log, f"Uploading reference video for {tag}...")
                vbytes, _src = _coerce_video_to_mp4_bytes(reference_video)
                vurl = _upload_video(api_key, vbytes)
                # singular *_url fields take a string; plural *_urls take a list
                if reference_video_field.endswith("_urls"):
                    payload_input[reference_video_field] = [vurl]
                else:
                    payload_input[reference_video_field] = vurl
            if reference_audio is not None:
                _log(log, f"Uploading reference audio for {tag}...")
                abytes, _src = _coerce_audio_to_wav_bytes(reference_audio)
                aurl = _upload_audio(api_key, abytes)
                if reference_audio_field.endswith("_urls"):
                    payload_input[reference_audio_field] = [aurl]
                else:
                    payload_input[reference_audio_field] = aurl

            payload = {"model": model, "input": payload_input}
            _log(log, f"Creating {tag} task...")
            task_id, create_text = _create_task(api_key, payload)
            _log(log, f"createTask response (elapsed={time.time() - start:.1f}s): {create_text}")
            _log(log, f"Task created with ID {task_id}. Polling...")

            record = _poll_task_until_complete(
                api_key, task_id, poll_interval_s, timeout_s, log, start
            )
            result_urls = _extract_result_urls(record)
            if not result_urls:
                raise RuntimeError(f"{tag} completed with no result URLs.")
            video_url = result_urls[0]
            _log(log, f"{tag} complete: {_truncate_url(video_url)}")
            video_bytes = _download_video(video_url)
            out = _video_bytes_to_comfy_video(video_bytes)
            _log_remaining_credits(log, record, api_key, _log)
            return out
        except TransientKieError:
            if attempt >= attempts:
                raise
            _log(log, f"Transient error on {tag}; retry {attempt}/{attempts} after {backoff}s")
            time.sleep(backoff)
    raise RuntimeError(f"{tag} failed after retries.")



def run_kie_audio_job(
    *,
    model: str,
    input_fields: dict[str, Any],
    log: bool = True,
    poll_interval_s: float = 2.0,
    timeout_s: int = DEFAULT_TIMEOUT_S,
    label: str | None = None,
) -> tuple[dict, str, str]:
    """Run a KIE createTask that returns audio. Returns (AUDIO, audio_url, task_id)."""
    tag = label or model
    api_key = _load_api_key()
    payload = {"model": model, "input": dict(input_fields)}
    _log(log, f"Creating {tag} task...")
    start = time.time()
    task_id, create_text = _create_task(api_key, payload)
    _log(log, f"createTask response (elapsed={time.time() - start:.1f}s): {create_text}")
    record = _poll_task_until_complete(api_key, task_id, poll_interval_s, timeout_s, log, start)
    result_urls = _extract_result_urls(record)
    if not result_urls:
        raise RuntimeError(f"{tag} completed with no result URLs.")
    audio_url = result_urls[0]
    _log(log, f"{tag} complete: downloading audio...")
    try:
        resp = requests.get(audio_url, timeout=180)
    except requests.RequestException as exc:
        raise RuntimeError(f"Failed to download audio: {exc}") from exc
    if resp.status_code != 200:
        raise RuntimeError(f"Failed to download audio HTTP {resp.status_code}")
    audio = _audio_bytes_to_comfy_audio(resp.content, "tts.mp3")
    try:
        import torch as _torch
        waveform = audio.get("waveform")
        if not isinstance(waveform, _torch.Tensor):
            waveform = _torch.as_tensor(waveform)
        if waveform.ndim == 1:
            waveform = waveform.unsqueeze(0)
        if waveform.ndim == 2:
            waveform = waveform.unsqueeze(0)
        audio["waveform"] = waveform
    except Exception as exc:
        raise RuntimeError(f"Failed to normalize AUDIO: {exc}") from exc
    _log_remaining_credits(log, record, api_key, _log)
    return audio, audio_url, str(task_id)
