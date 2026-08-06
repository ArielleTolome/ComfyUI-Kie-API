"""Additional KIE market nodes — keeps nodes.py from growing unboundedly.

Covers high-value models from docs.kie.ai that were missing from the pack:
  MiniMax H3, Seedream 5 Pro/Lite, Nano Banana 2 Lite, HappyHorse 1.1,
  Kling 3 Turbo, Flux-2 text-to-image, Z-Image, Grok Imagine upscale helpers.
"""
from __future__ import annotations

from .kie_api.generic_media import run_kie_audio_job, run_kie_image_job, run_kie_video_job
from .kie_api.suno_music import (
    MODEL_OPTIONS as SUNO_MODEL_OPTIONS,
    run_suno_add_vocals,
    run_suno_cover,
    run_suno_extend,
    run_suno_lyrics,
    run_suno_mashup,
    run_suno_midi,
    run_suno_music_video,
    run_suno_persona,
    run_suno_separate_vocals,
    run_suno_add_instrumental,
    run_suno_replace_section,
    run_suno_to_wav,
    run_suno_upload_cover,
    run_suno_upload_extend,
)
from .kie_api.jobs import DEFAULT_TIMEOUT_S


def _common_timeout_inputs():
    return {
        "poll_interval_s": ("FLOAT", {"default": 3.0, "min": 0.5, "max": 60.0, "step": 0.5}),
        "timeout_s": ("INT", {"default": DEFAULT_TIMEOUT_S, "min": 30, "max": 7200}),
        "log": ("BOOLEAN", {"default": True}),
        "retry_on_fail": ("BOOLEAN", {"default": True}),
    }


# ── MiniMax H3 ───────────────────────────────────────────────────────────────
class KIE_MiniMaxH3_T2V:
    """MiniMax H3 text-to-video (native stereo audio, up to 2K)."""

    CATEGORY = "KIE/Video/MiniMax H3"
    FUNCTION = "execute"
    RETURN_TYPES = ("VIDEO",)
    RETURN_NAMES = ("video",)

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "prompt": ("STRING", {"multiline": True, "default": ""}),
                "aspect_ratio": (["9:16", "16:9", "1:1", "4:3", "3:4", "21:9"], {"default": "9:16"}),
                "duration": ("INT", {"default": 15, "min": 4, "max": 15}),
                "resolution": (["2K", "768P"], {"default": "2K"}),
            },
            "optional": _common_timeout_inputs(),
        }

    def execute(self, prompt, aspect_ratio, duration, resolution,
                poll_interval_s=5.0, timeout_s=DEFAULT_TIMEOUT_S, log=True, retry_on_fail=True):
        video = run_kie_video_job(
            model="minimax-h3/text-to-video",
            prompt=prompt,
            input_fields={
                "aspect_ratio": aspect_ratio,
                "duration": int(duration),
                "resolution": resolution,
            },
            prompt_max_length=7000,
            poll_interval_s=poll_interval_s,
            timeout_s=timeout_s,
            log=log,
            retry_on_fail=retry_on_fail,
            label="MiniMax H3 T2V",
        )
        return (video,)


class KIE_MiniMaxH3_I2V:
    """MiniMax H3 image-to-video (first and/or last frame)."""

    CATEGORY = "KIE/Video/MiniMax H3"
    FUNCTION = "execute"
    RETURN_TYPES = ("VIDEO",)
    RETURN_NAMES = ("video",)

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "prompt": ("STRING", {"multiline": True, "default": ""}),
                "duration": ("INT", {"default": 15, "min": 4, "max": 15}),
                "resolution": (["2K", "768P"], {"default": "2K"}),
            },
            "optional": {
                "first_frame": ("IMAGE",),
                "last_frame": ("IMAGE",),
                **_common_timeout_inputs(),
            },
        }

    def execute(self, prompt, duration, resolution,
                first_frame=None, last_frame=None,
                poll_interval_s=5.0, timeout_s=DEFAULT_TIMEOUT_S, log=True, retry_on_fail=True):
        if first_frame is None and last_frame is None:
            raise ValueError("MiniMax H3 I2V requires first_frame and/or last_frame.")
        video = run_kie_video_job(
            model="minimax-h3/image-to-video",
            prompt=prompt,
            input_fields={
                "duration": int(duration),
                "resolution": resolution,
            },
            first_frame=first_frame,
            last_frame=last_frame,
            first_frame_field="first_frame_url",
            last_frame_field="last_frame_url",
            prompt_max_length=7000,
            poll_interval_s=poll_interval_s,
            timeout_s=timeout_s,
            log=log,
            retry_on_fail=retry_on_fail,
            label="MiniMax H3 I2V",
        )
        return (video,)


class KIE_MiniMaxH3_R2V:
    """MiniMax H3 reference-to-video (omni multimodal references)."""

    CATEGORY = "KIE/Video/MiniMax H3"
    FUNCTION = "execute"
    RETURN_TYPES = ("VIDEO",)
    RETURN_NAMES = ("video",)

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "prompt": ("STRING", {"multiline": True, "default": ""}),
                "aspect_ratio": (["9:16", "16:9", "1:1", "4:3", "3:4", "21:9", "adaptive"], {"default": "9:16"}),
                "duration": ("INT", {"default": 15, "min": 4, "max": 15}),
                "resolution": (["2K", "768P"], {"default": "2K"}),
            },
            "optional": {
                "reference_images": ("IMAGE",),
                "reference_video": ("VIDEO",),
                "reference_audio": ("AUDIO",),
                **_common_timeout_inputs(),
            },
        }

    def execute(self, prompt, aspect_ratio, duration, resolution,
                reference_images=None, reference_video=None, reference_audio=None,
                poll_interval_s=5.0, timeout_s=DEFAULT_TIMEOUT_S, log=True, retry_on_fail=True):
        fields = {
            "duration": int(duration),
            "resolution": resolution,
        }
        if aspect_ratio and aspect_ratio != "adaptive":
            fields["aspect_ratio"] = aspect_ratio
        video = run_kie_video_job(
            model="minimax-h3/reference-to-video",
            prompt=prompt,
            input_fields=fields,
            reference_images=reference_images,
            reference_video=reference_video,
            reference_audio=reference_audio,
            reference_images_field="image_urls",
            reference_video_field="video_urls",
            reference_audio_field="audio_urls",
            max_ref_images=9,
            prompt_max_length=7000,
            poll_interval_s=poll_interval_s,
            timeout_s=timeout_s,
            log=log,
            retry_on_fail=retry_on_fail,
            label="MiniMax H3 R2V",
        )
        return (video,)


# ── Seedream 5 ───────────────────────────────────────────────────────────────
_SEEDREAM5_AR = ["1:1", "4:3", "3:4", "16:9", "9:16", "2:3", "3:2", "21:9"]


class KIE_Seedream5_Pro_T2I:
    CATEGORY = "KIE/Image/Seedream"
    FUNCTION = "execute"
    RETURN_TYPES = ("IMAGE",)
    RETURN_NAMES = ("image",)

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "prompt": ("STRING", {"multiline": True, "default": ""}),
                "aspect_ratio": (_SEEDREAM5_AR, {"default": "1:1"}),
                "quality": (["basic", "high"], {"default": "basic"}),
                "output_format": (["png", "jpeg"], {"default": "png"}),
            },
            "optional": {
                "nsfw_checker": ("BOOLEAN", {"default": False}),
                **_common_timeout_inputs(),
            },
        }

    def execute(self, prompt, aspect_ratio, quality, output_format, nsfw_checker=False,
                poll_interval_s=2.0, timeout_s=DEFAULT_TIMEOUT_S, log=True, retry_on_fail=True):
        img = run_kie_image_job(
            model="seedream/5-pro-text-to-image",
            prompt=prompt,
            input_fields={
                "aspect_ratio": aspect_ratio,
                "quality": quality,
                "output_format": output_format,
                "nsfw_checker": bool(nsfw_checker),
            },
            prompt_max_length=5000,
            poll_interval_s=poll_interval_s,
            timeout_s=timeout_s,
            log=log,
            retry_on_fail=retry_on_fail,
            label="Seedream 5 Pro T2I",
        )
        return (img,)


class KIE_Seedream5_Pro_I2I:
    CATEGORY = "KIE/Image/Seedream"
    FUNCTION = "execute"
    RETURN_TYPES = ("IMAGE",)
    RETURN_NAMES = ("image",)

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "prompt": ("STRING", {"multiline": True, "default": ""}),
                "images": ("IMAGE",),
                "aspect_ratio": (_SEEDREAM5_AR, {"default": "1:1"}),
                "quality": (["basic", "high"], {"default": "basic"}),
                "output_format": (["png", "jpeg"], {"default": "png"}),
            },
            "optional": {
                "nsfw_checker": ("BOOLEAN", {"default": False}),
                **_common_timeout_inputs(),
            },
        }

    def execute(self, prompt, images, aspect_ratio, quality, output_format, nsfw_checker=False,
                poll_interval_s=2.0, timeout_s=DEFAULT_TIMEOUT_S, log=True, retry_on_fail=True):
        img = run_kie_image_job(
            model="seedream/5-pro-image-to-image",
            prompt=prompt,
            input_fields={
                "aspect_ratio": aspect_ratio,
                "quality": quality,
                "output_format": output_format,
                "nsfw_checker": bool(nsfw_checker),
            },
            images=images,
            image_field="image_urls",
            max_images=14,
            prompt_max_length=5000,
            poll_interval_s=poll_interval_s,
            timeout_s=timeout_s,
            log=log,
            retry_on_fail=retry_on_fail,
            label="Seedream 5 Pro I2I",
        )
        return (img,)


class KIE_Seedream5_Lite_T2I:
    CATEGORY = "KIE/Image/Seedream"
    FUNCTION = "execute"
    RETURN_TYPES = ("IMAGE",)
    RETURN_NAMES = ("image",)

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "prompt": ("STRING", {"multiline": True, "default": ""}),
                "aspect_ratio": (_SEEDREAM5_AR, {"default": "1:1"}),
                "quality": (["basic", "high"], {"default": "basic"}),
                "output_format": (["png", "jpeg"], {"default": "png"}),
            },
            "optional": _common_timeout_inputs(),
        }

    def execute(self, prompt, aspect_ratio, quality, output_format,
                poll_interval_s=2.0, timeout_s=DEFAULT_TIMEOUT_S, log=True, retry_on_fail=True):
        img = run_kie_image_job(
            model="seedream/5-lite-text-to-image",
            prompt=prompt,
            input_fields={
                "aspect_ratio": aspect_ratio,
                "quality": quality,
                "output_format": output_format,
            },
            prompt_max_length=5000,
            poll_interval_s=poll_interval_s,
            timeout_s=timeout_s,
            log=log,
            retry_on_fail=retry_on_fail,
            label="Seedream 5 Lite T2I",
        )
        return (img,)


class KIE_Seedream5_Lite_I2I:
    CATEGORY = "KIE/Image/Seedream"
    FUNCTION = "execute"
    RETURN_TYPES = ("IMAGE",)
    RETURN_NAMES = ("image",)

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "prompt": ("STRING", {"multiline": True, "default": ""}),
                "images": ("IMAGE",),
                "aspect_ratio": (_SEEDREAM5_AR, {"default": "1:1"}),
                "quality": (["basic", "high"], {"default": "basic"}),
                "output_format": (["png", "jpeg"], {"default": "png"}),
            },
            "optional": _common_timeout_inputs(),
        }

    def execute(self, prompt, images, aspect_ratio, quality, output_format,
                poll_interval_s=2.0, timeout_s=DEFAULT_TIMEOUT_S, log=True, retry_on_fail=True):
        img = run_kie_image_job(
            model="seedream/5-lite-image-to-image",
            prompt=prompt,
            input_fields={
                "aspect_ratio": aspect_ratio,
                "quality": quality,
                "output_format": output_format,
            },
            images=images,
            image_field="image_urls",
            max_images=14,
            prompt_max_length=5000,
            poll_interval_s=poll_interval_s,
            timeout_s=timeout_s,
            log=log,
            retry_on_fail=retry_on_fail,
            label="Seedream 5 Lite I2I",
        )
        return (img,)


# ── Nano Banana 2 Lite ───────────────────────────────────────────────────────
_NB2_AR = [
    "auto", "1:1", "1:4", "1:8", "2:3", "3:2", "3:4", "4:1", "4:3",
    "4:5", "5:4", "8:1", "9:16", "16:9", "21:9",
]


class KIE_NanoBanana2Lite_Image:
    CATEGORY = "KIE/Image/Google"
    FUNCTION = "execute"
    RETURN_TYPES = ("IMAGE",)
    RETURN_NAMES = ("image",)

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "prompt": ("STRING", {"multiline": True, "default": ""}),
                "aspect_ratio": (_NB2_AR, {"default": "auto"}),
            },
            "optional": {
                "images": ("IMAGE",),
                **_common_timeout_inputs(),
            },
        }

    def execute(self, prompt, aspect_ratio, images=None,
                poll_interval_s=2.0, timeout_s=DEFAULT_TIMEOUT_S, log=True, retry_on_fail=True):
        img = run_kie_image_job(
            model="nano-banana-2-lite",
            prompt=prompt,
            input_fields={"aspect_ratio": aspect_ratio},
            images=images,
            image_field="image_urls",
            max_images=10,
            prompt_max_length=20000,
            poll_interval_s=poll_interval_s,
            timeout_s=timeout_s,
            log=log,
            retry_on_fail=retry_on_fail,
            label="Nano Banana 2 Lite",
        )
        return (img,)


# ── HappyHorse 1.1 ───────────────────────────────────────────────────────────
_HH_AR = ["16:9", "9:16", "1:1", "4:3", "3:4", "4:5", "5:4", "9:21", "21:9"]


class KIE_HappyHorse11_T2V:
    CATEGORY = "KIE/Video/HappyHorse"
    FUNCTION = "execute"
    RETURN_TYPES = ("VIDEO",)
    RETURN_NAMES = ("video",)

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "prompt": ("STRING", {"multiline": True, "default": ""}),
                "resolution": (["720p", "1080p"], {"default": "1080p"}),
                "aspect_ratio": (_HH_AR, {"default": "16:9"}),
                "duration": ("INT", {"default": 5, "min": 3, "max": 15}),
            },
            "optional": _common_timeout_inputs(),
        }

    def execute(self, prompt, resolution, aspect_ratio, duration,
                poll_interval_s=5.0, timeout_s=DEFAULT_TIMEOUT_S, log=True, retry_on_fail=True):
        video = run_kie_video_job(
            model="happyhorse-1-1/text-to-video",
            prompt=prompt,
            input_fields={
                "resolution": resolution,
                "aspect_ratio": aspect_ratio,
                "duration": int(duration),
            },
            prompt_max_length=4999,
            poll_interval_s=poll_interval_s,
            timeout_s=timeout_s,
            log=log,
            retry_on_fail=retry_on_fail,
            label="HappyHorse 1.1 T2V",
        )
        return (video,)


class KIE_HappyHorse11_I2V:
    CATEGORY = "KIE/Video/HappyHorse"
    FUNCTION = "execute"
    RETURN_TYPES = ("VIDEO",)
    RETURN_NAMES = ("video",)

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "prompt": ("STRING", {"multiline": True, "default": ""}),
                "image": ("IMAGE",),
                "resolution": (["720p", "1080p"], {"default": "1080p"}),
                "duration": ("INT", {"default": 5, "min": 3, "max": 15}),
            },
            "optional": _common_timeout_inputs(),
        }

    def execute(self, prompt, image, resolution, duration,
                poll_interval_s=5.0, timeout_s=DEFAULT_TIMEOUT_S, log=True, retry_on_fail=True):
        video = run_kie_video_job(
            model="happyhorse-1-1/image-to-video",
            prompt=prompt,
            input_fields={
                "resolution": resolution,
                "duration": int(duration),
            },
            first_frame=image,
            first_frame_field="image_url",
            prompt_max_length=4999,
            poll_interval_s=poll_interval_s,
            timeout_s=timeout_s,
            log=log,
            retry_on_fail=retry_on_fail,
            label="HappyHorse 1.1 I2V",
        )
        return (video,)


class KIE_HappyHorse11_R2V:
    CATEGORY = "KIE/Video/HappyHorse"
    FUNCTION = "execute"
    RETURN_TYPES = ("VIDEO",)
    RETURN_NAMES = ("video",)

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "prompt": ("STRING", {"multiline": True, "default": ""}),
                "resolution": (["720p", "1080p"], {"default": "1080p"}),
                "aspect_ratio": (_HH_AR, {"default": "16:9"}),
                "duration": ("INT", {"default": 5, "min": 3, "max": 15}),
            },
            "optional": {
                "reference_images": ("IMAGE",),
                **_common_timeout_inputs(),
            },
        }

    def execute(self, prompt, resolution, aspect_ratio, duration, reference_images=None,
                poll_interval_s=5.0, timeout_s=DEFAULT_TIMEOUT_S, log=True, retry_on_fail=True):
        video = run_kie_video_job(
            model="happyhorse-1-1/reference-to-video",
            prompt=prompt,
            input_fields={
                "resolution": resolution,
                "aspect_ratio": aspect_ratio,
                "duration": int(duration),
            },
            reference_images=reference_images,
            reference_images_field="image_urls",
            max_ref_images=9,
            prompt_max_length=4999,
            poll_interval_s=poll_interval_s,
            timeout_s=timeout_s,
            log=log,
            retry_on_fail=retry_on_fail,
            label="HappyHorse 1.1 R2V",
        )
        return (video,)


# ── Kling 3 Turbo ────────────────────────────────────────────────────────────
class KIE_Kling3Turbo_T2V:
    CATEGORY = "KIE/Video/Kling"
    FUNCTION = "execute"
    RETURN_TYPES = ("VIDEO",)
    RETURN_NAMES = ("video",)

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "prompt": ("STRING", {"multiline": True, "default": ""}),
                "aspect_ratio": (["16:9", "9:16", "1:1"], {"default": "9:16"}),
                "duration": ([str(i) for i in range(3, 16)], {"default": "5"}),
                "resolution": (["720p", "1080p"], {"default": "720p"}),
            },
            "optional": _common_timeout_inputs(),
        }

    def execute(self, prompt, aspect_ratio, duration, resolution,
                poll_interval_s=5.0, timeout_s=DEFAULT_TIMEOUT_S, log=True, retry_on_fail=True):
        fields = {
            "aspect_ratio": aspect_ratio,
            "duration": str(duration),
            "resolution": resolution,
        }
        video = run_kie_video_job(
            model="kling/v3-turbo-text-to-video",
            prompt=prompt,
            input_fields=fields,
            prompt_max_length=2500,
            poll_interval_s=poll_interval_s,
            timeout_s=timeout_s,
            log=log,
            retry_on_fail=retry_on_fail,
            label="Kling 3 Turbo T2V",
        )
        return (video,)


class KIE_Kling3Turbo_I2V:
    CATEGORY = "KIE/Video/Kling"
    FUNCTION = "execute"
    RETURN_TYPES = ("VIDEO",)
    RETURN_NAMES = ("video",)

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "prompt": ("STRING", {"multiline": True, "default": ""}),
                "image": ("IMAGE",),
                "duration": ([str(i) for i in range(3, 16)], {"default": "5"}),
                "resolution": (["720p", "1080p"], {"default": "720p"}),
            },
            "optional": {
                "tail_image": ("IMAGE",),
                **_common_timeout_inputs(),
            },
        }

    def execute(self, prompt, image, duration, resolution, tail_image=None,
                poll_interval_s=5.0, timeout_s=DEFAULT_TIMEOUT_S, log=True, retry_on_fail=True):
        fields = {
            "duration": str(duration),
            "resolution": resolution,
        }
        video = run_kie_video_job(
            model="kling/v3-turbo-image-to-video",
            prompt=prompt,
            input_fields=fields,
            first_frame=image,
            last_frame=tail_image,
            first_frame_field="image_url",
            last_frame_field="image_tail_url",
            prompt_max_length=2500,
            poll_interval_s=poll_interval_s,
            timeout_s=timeout_s,
            log=log,
            retry_on_fail=retry_on_fail,
            label="Kling 3 Turbo I2V",
        )
        return (video,)


# ── Flux-2 Text-to-Image ─────────────────────────────────────────────────────
class KIE_Flux2_T2I:
    CATEGORY = "KIE/Image/Flux"
    FUNCTION = "execute"
    RETURN_TYPES = ("IMAGE",)
    RETURN_NAMES = ("image",)

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "prompt": ("STRING", {"multiline": True, "default": ""}),
                "model": (["flux-2/pro-text-to-image", "flux-2/flex-text-to-image"], {"default": "flux-2/pro-text-to-image"}),
                "aspect_ratio": (["1:1", "4:3", "3:4", "16:9", "9:16", "3:2", "2:3", "21:9"], {"default": "1:1"}),
            },
            "optional": _common_timeout_inputs(),
        }

    def execute(self, prompt, model, aspect_ratio,
                poll_interval_s=2.0, timeout_s=DEFAULT_TIMEOUT_S, log=True, retry_on_fail=True):
        img = run_kie_image_job(
            model=model,
            prompt=prompt,
            input_fields={"aspect_ratio": aspect_ratio},
            prompt_max_length=5000,
            poll_interval_s=poll_interval_s,
            timeout_s=timeout_s,
            log=log,
            retry_on_fail=retry_on_fail,
            label=f"Flux-2 T2I ({model})",
        )
        return (img,)


# ── Z-Image ──────────────────────────────────────────────────────────────────
class KIE_ZImage_T2I:
    CATEGORY = "KIE/Image"
    FUNCTION = "execute"
    RETURN_TYPES = ("IMAGE",)
    RETURN_NAMES = ("image",)

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "prompt": ("STRING", {"multiline": True, "default": ""}),
                "aspect_ratio": (["1:1", "16:9", "9:16", "4:3", "3:4"], {"default": "1:1"}),
            },
            "optional": _common_timeout_inputs(),
        }

    def execute(self, prompt, aspect_ratio,
                poll_interval_s=2.0, timeout_s=DEFAULT_TIMEOUT_S, log=True, retry_on_fail=True):
        img = run_kie_image_job(
            model="z-image",
            prompt=prompt,
            input_fields={"aspect_ratio": aspect_ratio},
            prompt_max_length=5000,
            poll_interval_s=poll_interval_s,
            timeout_s=timeout_s,
            log=log,
            retry_on_fail=retry_on_fail,
            label="Z-Image",
        )
        return (img,)


# ── Grok Imagine Upscale (1080p) ─────────────────────────────────────────────
class KIE_GrokImagine_Upscale:
    """Upscale a Grok Imagine video task result to 1080p (Kie Aug 2026)."""

    CATEGORY = "KIE/Video/Grok"
    FUNCTION = "execute"
    RETURN_TYPES = ("VIDEO",)
    RETURN_NAMES = ("video",)

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "task_id": ("STRING", {"default": ""}),
            },
            "optional": {
                "prompt": ("STRING", {"multiline": True, "default": "upscale"}),
                **_common_timeout_inputs(),
            },
        }

    def execute(self, task_id, prompt="upscale",
                poll_interval_s=5.0, timeout_s=DEFAULT_TIMEOUT_S, log=True, retry_on_fail=True):
        if not task_id.strip():
            raise ValueError("task_id is required (from a Grok Imagine generation).")
        video = run_kie_video_job(
            model="grok-imagine/upscale",
            prompt=prompt or "upscale",
            input_fields={"task_id": task_id.strip()},
            require_prompt=False,
            prompt_max_length=500,
            poll_interval_s=poll_interval_s,
            timeout_s=timeout_s,
            log=log,
            retry_on_fail=retry_on_fail,
            label="Grok Imagine Upscale",
        )
        return (video,)



# ── Kling AI Avatar ──────────────────────────────────────────────────────────
class KIE_KlingAIAvatar:
    """Kling AI Avatar Pro/Standard — talking-head from image + audio."""

    CATEGORY = "KIE/Video/Kling"
    FUNCTION = "execute"
    RETURN_TYPES = ("VIDEO",)
    RETURN_NAMES = ("video",)

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image": ("IMAGE",),
                "audio": ("AUDIO",),
                "model": (["kling/ai-avatar-pro", "kling/ai-avatar-standard"], {"default": "kling/ai-avatar-pro"}),
                "prompt": ("STRING", {"multiline": True, "default": ""}),
            },
            "optional": _common_timeout_inputs(),
        }

    def execute(self, image, audio, model, prompt="",
                poll_interval_s=5.0, timeout_s=DEFAULT_TIMEOUT_S, log=True, retry_on_fail=True):
        # Avatar API requires image_url + audio_url (strings). Use generic with custom fields.
        from .kie_api.generic_media import run_kie_video_job
        video = run_kie_video_job(
            model=model,
            prompt=prompt if prompt.strip() else " ",
            input_fields={},
            first_frame=image,
            reference_audio=audio,
            first_frame_field="image_url",
            reference_audio_field="audio_url",
            require_prompt=False,
            prompt_max_length=5000,
            poll_interval_s=poll_interval_s,
            timeout_s=timeout_s,
            log=log,
            retry_on_fail=retry_on_fail,
            label=f"Kling Avatar ({model})",
        )
        return (video,)


# ── HappyHorse video-edit ────────────────────────────────────────────────────
class KIE_HappyHorse_VideoEdit:
    CATEGORY = "KIE/Video/HappyHorse"
    FUNCTION = "execute"
    RETURN_TYPES = ("VIDEO",)
    RETURN_NAMES = ("video",)

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "prompt": ("STRING", {"multiline": True, "default": ""}),
                "video": ("VIDEO",),
                "resolution": (["720p", "1080p"], {"default": "1080p"}),
                "audio_setting": (["auto", "origin"], {"default": "auto"}),
            },
            "optional": {
                "reference_images": ("IMAGE",),
                "seed": ("INT", {"default": 0, "min": 0, "max": 2147483647}),
                **_common_timeout_inputs(),
            },
        }

    def execute(self, prompt, video, resolution, audio_setting, reference_images=None, seed=0,
                poll_interval_s=5.0, timeout_s=DEFAULT_TIMEOUT_S, log=True, retry_on_fail=True):
        fields = {
            "resolution": resolution,
            "audio_setting": audio_setting,
        }
        if seed:
            fields["seed"] = int(seed)
        video_out = run_kie_video_job(
            model="happyhorse/video-edit",
            prompt=prompt,
            input_fields=fields,
            reference_video=video,
            reference_images=reference_images,
            reference_video_field="video_url",
            reference_images_field="reference_image",
            max_ref_images=5,
            prompt_max_length=5000,
            poll_interval_s=poll_interval_s,
            timeout_s=timeout_s,
            log=log,
            retry_on_fail=retry_on_fail,
            label="HappyHorse Video Edit",
        )
        return (video_out,)


# ── Kling 2.1 Master (still useful legacy) ───────────────────────────────────
class KIE_Kling21Master_T2V:
    CATEGORY = "KIE/Video/Kling"
    FUNCTION = "execute"
    RETURN_TYPES = ("VIDEO",)
    RETURN_NAMES = ("video",)

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "prompt": ("STRING", {"multiline": True, "default": ""}),
                "aspect_ratio": (["16:9", "9:16", "1:1"], {"default": "9:16"}),
                "duration": (["5", "10"], {"default": "5"}),
            },
            "optional": {
                "negative_prompt": ("STRING", {"multiline": True, "default": ""}),
                "cfg_scale": ("FLOAT", {"default": 0.5, "min": 0.0, "max": 1.0, "step": 0.05}),
                **_common_timeout_inputs(),
            },
        }

    def execute(self, prompt, aspect_ratio, duration, negative_prompt="", cfg_scale=0.5,
                poll_interval_s=5.0, timeout_s=DEFAULT_TIMEOUT_S, log=True, retry_on_fail=True):
        fields = {
            "aspect_ratio": aspect_ratio,
            "duration": str(duration),
            "cfg_scale": float(cfg_scale),
        }
        if negative_prompt.strip():
            fields["negative_prompt"] = negative_prompt.strip()
        video = run_kie_video_job(
            model="kling/v2-1-master-text-to-video",
            prompt=prompt,
            input_fields=fields,
            prompt_max_length=2500,
            poll_interval_s=poll_interval_s,
            timeout_s=timeout_s,
            log=log,
            retry_on_fail=retry_on_fail,
            label="Kling 2.1 Master T2V",
        )
        return (video,)


class KIE_Kling21Master_I2V:
    CATEGORY = "KIE/Video/Kling"
    FUNCTION = "execute"
    RETURN_TYPES = ("VIDEO",)
    RETURN_NAMES = ("video",)

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "prompt": ("STRING", {"multiline": True, "default": ""}),
                "image": ("IMAGE",),
                "duration": (["5", "10"], {"default": "5"}),
            },
            "optional": {
                "negative_prompt": ("STRING", {"multiline": True, "default": ""}),
                "cfg_scale": ("FLOAT", {"default": 0.5, "min": 0.0, "max": 1.0, "step": 0.05}),
                **_common_timeout_inputs(),
            },
        }

    def execute(self, prompt, image, duration, negative_prompt="", cfg_scale=0.5,
                poll_interval_s=5.0, timeout_s=DEFAULT_TIMEOUT_S, log=True, retry_on_fail=True):
        fields = {
            "duration": str(duration),
            "cfg_scale": float(cfg_scale),
        }
        if negative_prompt.strip():
            fields["negative_prompt"] = negative_prompt.strip()
        video = run_kie_video_job(
            model="kling/v2-1-master-image-to-video",
            prompt=prompt,
            input_fields=fields,
            first_frame=image,
            first_frame_field="image_url",
            prompt_max_length=2500,
            poll_interval_s=poll_interval_s,
            timeout_s=timeout_s,
            log=log,
            retry_on_fail=retry_on_fail,
            label="Kling 2.1 Master I2V",
        )
        return (video,)



# ── Suno Extend ──────────────────────────────────────────────────────────────
class KIE_Suno_Extend:
    """Extend an existing Suno track by audioId (Kie /api/v1/generate/extend)."""

    CATEGORY = "KIE/Audio/Suno"
    FUNCTION = "execute"
    RETURN_TYPES = ("AUDIO", "AUDIO", "STRING", "IMAGE", "IMAGE")
    RETURN_NAMES = ("audio_1", "audio_2", "record_json", "cover_1", "cover_2")

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "audio_id": ("STRING", {"default": ""}),
                "model": (list(SUNO_MODEL_OPTIONS), {"default": "V5"}),
                "default_param_flag": ("BOOLEAN", {"default": False}),
            },
            "optional": {
                "prompt": ("STRING", {"multiline": True, "default": ""}),
                "style": ("STRING", {"default": ""}),
                "title": ("STRING", {"default": ""}),
                "continue_at": ("FLOAT", {"default": 60.0, "min": 0.0, "max": 600.0, "step": 0.5}),
                "instrumental": ("BOOLEAN", {"default": False}),
                "negative_tags": ("STRING", {"default": ""}),
                "vocal_gender": (["", "m", "f"], {"default": ""}),
                "poll_interval_s": ("FLOAT", {"default": 30.0, "min": 5.0, "max": 120.0}),
                "timeout_s": ("INT", {"default": 1800, "min": 60, "max": 7200}),
                "log": ("BOOLEAN", {"default": True}),
            },
        }

    def execute(
        self,
        audio_id,
        model,
        default_param_flag=False,
        prompt="",
        style="",
        title="",
        continue_at=60.0,
        instrumental=False,
        negative_tags="",
        vocal_gender="",
        poll_interval_s=30.0,
        timeout_s=1800,
        log=True,
    ):
        return run_suno_extend(
            audio_id=audio_id,
            model=model,
            default_param_flag=bool(default_param_flag),
            prompt=prompt,
            style=style,
            title=title,
            continue_at=float(continue_at),
            instrumental=bool(instrumental),
            negative_tags=negative_tags or None,
            vocal_gender=vocal_gender or None,
            poll_interval_s=float(poll_interval_s),
            timeout_s=int(timeout_s),
            log=bool(log),
        )



# ── Suno Cover + Stems ───────────────────────────────────────────────────────
class KIE_Suno_Cover:
    """Generate personalized cover images for a completed Suno music task."""

    CATEGORY = "KIE/Audio/Suno"
    FUNCTION = "execute"
    RETURN_TYPES = ("IMAGE", "IMAGE", "STRING")
    RETURN_NAMES = ("cover_1", "cover_2", "record_json")

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "task_id": ("STRING", {"default": "", "tooltip": "Original music generation taskId"}),
            },
            "optional": {
                "poll_interval_s": ("FLOAT", {"default": 10.0, "min": 2.0, "max": 60.0}),
                "timeout_s": ("INT", {"default": 900, "min": 60, "max": 3600}),
                "log": ("BOOLEAN", {"default": True}),
            },
        }

    def execute(self, task_id, poll_interval_s=10.0, timeout_s=900, log=True):
        return run_suno_cover(
            task_id=task_id,
            poll_interval_s=float(poll_interval_s),
            timeout_s=int(timeout_s),
            log=bool(log),
        )


class KIE_Suno_SeparateVocals:
    """Separate vocals / instrumental (or multi-stem) from a Suno track."""

    CATEGORY = "KIE/Audio/Suno"
    FUNCTION = "execute"
    RETURN_TYPES = ("AUDIO", "AUDIO", "STRING")
    RETURN_NAMES = ("vocal", "instrumental", "record_json")

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "separation_type": (
                    ["separate_vocal", "split_stem", "split_stem_advanced"],
                    {"default": "separate_vocal"},
                ),
            },
            "optional": {
                "task_id": ("STRING", {"default": ""}),
                "audio_id": ("STRING", {"default": ""}),
                "audio_url": ("STRING", {"default": ""}),
                "stem_name": ("STRING", {"default": "Lead Vocal"}),
                "poll_interval_s": ("FLOAT", {"default": 10.0, "min": 2.0, "max": 60.0}),
                "timeout_s": ("INT", {"default": 1200, "min": 60, "max": 7200}),
                "log": ("BOOLEAN", {"default": True}),
            },
        }

    def execute(
        self,
        separation_type="separate_vocal",
        task_id="",
        audio_id="",
        audio_url="",
        stem_name="Lead Vocal",
        poll_interval_s=10.0,
        timeout_s=1200,
        log=True,
    ):
        return run_suno_separate_vocals(
            task_id=task_id,
            audio_id=audio_id,
            audio_url=audio_url,
            separation_type=separation_type,
            stem_name=stem_name,
            poll_interval_s=float(poll_interval_s),
            timeout_s=int(timeout_s),
            log=bool(log),
        )



# ── Suno MIDI + Persona ──────────────────────────────────────────────────────
class KIE_Suno_MIDI:
    """Generate MIDI note data from a completed vocal-separation task."""

    CATEGORY = "KIE/Audio/Suno"
    FUNCTION = "execute"
    RETURN_TYPES = ("STRING", "STRING")
    RETURN_NAMES = ("midi_json", "record_json")

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "task_id": ("STRING", {"default": "", "tooltip": "Vocal separation taskId"}),
            },
            "optional": {
                "audio_id": ("STRING", {"default": "", "tooltip": "Optional stem audioId from originData"}),
                "poll_interval_s": ("FLOAT", {"default": 10.0, "min": 2.0, "max": 60.0}),
                "timeout_s": ("INT", {"default": 1200, "min": 60, "max": 7200}),
                "log": ("BOOLEAN", {"default": True}),
            },
        }

    def execute(self, task_id, audio_id="", poll_interval_s=10.0, timeout_s=1200, log=True):
        return run_suno_midi(
            task_id=task_id,
            audio_id=audio_id,
            poll_interval_s=float(poll_interval_s),
            timeout_s=int(timeout_s),
            log=bool(log),
        )


class KIE_Suno_Persona:
    """Create a reusable Suno Persona from a completed music track."""

    CATEGORY = "KIE/Audio/Suno"
    FUNCTION = "execute"
    RETURN_TYPES = ("STRING", "STRING")
    RETURN_NAMES = ("persona_id", "record_json")

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "task_id": ("STRING", {"default": ""}),
                "audio_id": ("STRING", {"default": ""}),
                "name": ("STRING", {"default": ""}),
                "description": ("STRING", {"multiline": True, "default": ""}),
            },
            "optional": {
                "vocal_start": ("FLOAT", {"default": 0.0, "min": 0.0, "max": 600.0, "step": 0.1}),
                "vocal_end": ("FLOAT", {"default": 30.0, "min": 0.0, "max": 600.0, "step": 0.1}),
                "style": ("STRING", {"default": ""}),
                "log": ("BOOLEAN", {"default": True}),
            },
        }

    def execute(
        self,
        task_id,
        audio_id,
        name,
        description,
        vocal_start=0.0,
        vocal_end=30.0,
        style="",
        log=True,
    ):
        return run_suno_persona(
            task_id=task_id,
            audio_id=audio_id,
            name=name,
            description=description,
            vocal_start=float(vocal_start),
            vocal_end=float(vocal_end),
            style=style,
            log=bool(log),
        )



# ── ElevenLabs TTS ───────────────────────────────────────────────────────────
_ELEVEN_VOICES = [
    ("EkK5I93UQWFDigLMpZcX", "James"),
    ("Z3R5wn05IrDiVCyEkUrK", "Arabella"),
    ("NNl6r8mD7vthiJatiJt1", "Bradford"),
    ("YOq2y2Up4RgXP2HyXjE5", "Xavier"),
    ("B8gJV1IhpuegLxdpXFOE", "Kuon"),
    ("2zRM7PkgwBPiau2jvVXc", "Monika Sogam"),
    ("1SM7GgM6IMuvQlz2BwM3", "Mark Casual"),
    ("5l5f8iK3YPeGga21rQIX", "Adeline"),
    ("scOwDtmlUjD3prqpp97I", "Sam"),
    ("NOpBlnGInO9m6vDvFkFC", "Spuds Oxley"),
    ("BZgkqPqms7Kj9ulSkVzn", "Eve"),
    ("TX3LPaxmHKxFdv7VOQHJ", "Liam"),
    ("N2lVS1w4EtoT3dr4eOWO", "Callum"),
    ("FGY2WhTYpPnrIDTdsKH5", "Laura"),
    ("UgBBYS2sOqTuMpoF3BR0", "Mark Natural"),
    ("hpp4J3VqNfWAUOO0d1Us", "Bella"),
    ("nPczCjzI2devNBz1zQrb", "Brian"),
]
_ELEVEN_VOICE_IDS = [v[0] for v in _ELEVEN_VOICES]
_ELEVEN_VOICE_LABELS = {v[0]: f"{v[1]} ({v[0][:6]}…)" for v in _ELEVEN_VOICES}


class KIE_ElevenLabs_TTS:
    """ElevenLabs multilingual v2 TTS via Kie createTask."""

    CATEGORY = "KIE/Audio/ElevenLabs"
    FUNCTION = "execute"
    RETURN_TYPES = ("AUDIO", "STRING", "STRING")
    RETURN_NAMES = ("audio", "audio_url", "task_id")

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "text": ("STRING", {"multiline": True, "default": ""}),
                "voice": (_ELEVEN_VOICE_IDS, {"default": _ELEVEN_VOICE_IDS[0]}),
            },
            "optional": {
                "voice_id_override": ("STRING", {"default": "", "tooltip": "Optional raw voice ID override"}),
                "stability": ("FLOAT", {"default": 0.5, "min": 0.0, "max": 1.0, "step": 0.05}),
                "similarity_boost": ("FLOAT", {"default": 0.75, "min": 0.0, "max": 1.0, "step": 0.05}),
                "style": ("FLOAT", {"default": 0.0, "min": 0.0, "max": 1.0, "step": 0.05}),
                "speed": ("FLOAT", {"default": 1.0, "min": 0.7, "max": 1.2, "step": 0.05}),
                "log": ("BOOLEAN", {"default": True}),
                "timeout_s": ("INT", {"default": 600, "min": 60, "max": 3600}),
            },
        }

    def execute(
        self,
        text,
        voice,
        voice_id_override="",
        stability=0.5,
        similarity_boost=0.75,
        style=0.0,
        speed=1.0,
        log=True,
        timeout_s=600,
    ):
        vid = (voice_id_override or "").strip() or voice
        fields = {
            "text": text,
            "voice": vid,
            "stability": float(stability),
            "similarity_boost": float(similarity_boost),
            "style": float(style),
            "speed": float(speed),
        }
        return run_kie_audio_job(
            model="elevenlabs/text-to-speech-multilingual-v2",
            input_fields=fields,
            log=bool(log),
            timeout_s=int(timeout_s),
            label="ElevenLabs TTS",
        )



# ── Suno Mashup / Add Vocals / Lyrics ────────────────────────────────────────
class KIE_Suno_Mashup:
    """Mashup two audio URLs into a new dual-track generation."""

    CATEGORY = "KIE/Audio/Suno"
    FUNCTION = "execute"
    RETURN_TYPES = ("AUDIO", "AUDIO", "STRING", "IMAGE", "IMAGE")
    RETURN_NAMES = ("audio_1", "audio_2", "record_json", "cover_1", "cover_2")

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "upload_url_1": ("STRING", {"default": ""}),
                "upload_url_2": ("STRING", {"default": ""}),
                "model": (list(SUNO_MODEL_OPTIONS), {"default": "V5"}),
            },
            "optional": {
                "custom_mode": ("BOOLEAN", {"default": False}),
                "instrumental": ("BOOLEAN", {"default": False}),
                "prompt": ("STRING", {"multiline": True, "default": ""}),
                "style": ("STRING", {"default": "Pop"}),
                "title": ("STRING", {"default": "Mashup"}),
                "vocal_gender": (["", "m", "f"], {"default": ""}),
                "poll_interval_s": ("FLOAT", {"default": 30.0, "min": 5.0, "max": 120.0}),
                "timeout_s": ("INT", {"default": 1800, "min": 60, "max": 7200}),
                "log": ("BOOLEAN", {"default": True}),
            },
        }

    def execute(
        self,
        upload_url_1,
        upload_url_2,
        model="V5",
        custom_mode=False,
        instrumental=False,
        prompt="",
        style="Pop",
        title="Mashup",
        vocal_gender="",
        poll_interval_s=30.0,
        timeout_s=1800,
        log=True,
    ):
        return run_suno_mashup(
            upload_url_1=upload_url_1,
            upload_url_2=upload_url_2,
            model=model,
            custom_mode=bool(custom_mode),
            instrumental=bool(instrumental),
            prompt=prompt,
            style=style,
            title=title,
            vocal_gender=vocal_gender or None,
            poll_interval_s=float(poll_interval_s),
            timeout_s=int(timeout_s),
            log=bool(log),
        )


class KIE_Suno_AddVocals:
    """Add vocals to an uploaded audio/instrumental URL."""

    CATEGORY = "KIE/Audio/Suno"
    FUNCTION = "execute"
    RETURN_TYPES = ("AUDIO", "AUDIO", "STRING", "IMAGE", "IMAGE")
    RETURN_NAMES = ("audio_1", "audio_2", "record_json", "cover_1", "cover_2")

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "upload_url": ("STRING", {"default": ""}),
                "prompt": ("STRING", {"multiline": True, "default": ""}),
                "title": ("STRING", {"default": ""}),
                "style": ("STRING", {"default": "Pop"}),
                "model": (["V4_5PLUS", "V5", "V5_5"], {"default": "V5"}),
            },
            "optional": {
                "negative_tags": ("STRING", {"default": ""}),
                "vocal_gender": (["", "m", "f"], {"default": ""}),
                "style_weight": ("FLOAT", {"default": 0.65, "min": 0.0, "max": 1.0, "step": 0.01}),
                "weirdness_constraint": ("FLOAT", {"default": 0.5, "min": 0.0, "max": 1.0, "step": 0.01}),
                "audio_weight": ("FLOAT", {"default": 0.65, "min": 0.0, "max": 1.0, "step": 0.01}),
                "poll_interval_s": ("FLOAT", {"default": 30.0, "min": 5.0, "max": 120.0}),
                "timeout_s": ("INT", {"default": 1800, "min": 60, "max": 7200}),
                "log": ("BOOLEAN", {"default": True}),
            },
        }

    def execute(
        self,
        upload_url,
        prompt,
        title,
        style="Pop",
        model="V5",
        negative_tags="",
        vocal_gender="",
        style_weight=0.65,
        weirdness_constraint=0.5,
        audio_weight=0.65,
        poll_interval_s=30.0,
        timeout_s=1800,
        log=True,
    ):
        return run_suno_add_vocals(
            upload_url=upload_url,
            prompt=prompt,
            title=title,
            style=style,
            negative_tags=negative_tags,
            model=model,
            vocal_gender=vocal_gender or None,
            style_weight=float(style_weight),
            weirdness_constraint=float(weirdness_constraint),
            audio_weight=float(audio_weight),
            poll_interval_s=float(poll_interval_s),
            timeout_s=int(timeout_s),
            log=bool(log),
        )


class KIE_Suno_Lyrics:
    """Generate lyric variations from a short prompt (max 200 chars)."""

    CATEGORY = "KIE/Audio/Suno"
    FUNCTION = "execute"
    RETURN_TYPES = ("STRING", "STRING", "STRING")
    RETURN_NAMES = ("lyrics_1", "lyrics_2", "record_json")

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "prompt": ("STRING", {"multiline": True, "default": ""}),
            },
            "optional": {
                "poll_interval_s": ("FLOAT", {"default": 5.0, "min": 2.0, "max": 60.0}),
                "timeout_s": ("INT", {"default": 600, "min": 30, "max": 3600}),
                "log": ("BOOLEAN", {"default": True}),
            },
        }

    def execute(self, prompt, poll_interval_s=5.0, timeout_s=600, log=True):
        return run_suno_lyrics(
            prompt=prompt,
            poll_interval_s=float(poll_interval_s),
            timeout_s=int(timeout_s),
            log=bool(log),
        )



# ── Suno WAV / Music Video / Upload Cover ────────────────────────────────────
class KIE_Suno_ToWAV:
    """Convert a generated Suno track to WAV."""

    CATEGORY = "KIE/Audio/Suno"
    FUNCTION = "execute"
    RETURN_TYPES = ("AUDIO", "STRING", "STRING")
    RETURN_NAMES = ("audio", "wav_url", "record_json")

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "task_id": ("STRING", {"default": ""}),
                "audio_id": ("STRING", {"default": ""}),
            },
            "optional": {
                "poll_interval_s": ("FLOAT", {"default": 5.0, "min": 2.0, "max": 60.0}),
                "timeout_s": ("INT", {"default": 900, "min": 60, "max": 3600}),
                "log": ("BOOLEAN", {"default": True}),
            },
        }

    def execute(self, task_id, audio_id, poll_interval_s=5.0, timeout_s=900, log=True):
        return run_suno_to_wav(
            task_id=task_id,
            audio_id=audio_id,
            poll_interval_s=float(poll_interval_s),
            timeout_s=int(timeout_s),
            log=bool(log),
        )


class KIE_Suno_MusicVideo:
    """Create a visualized MP4 from a generated Suno track."""

    CATEGORY = "KIE/Audio/Suno"
    FUNCTION = "execute"
    RETURN_TYPES = ("STRING", "STRING", "STRING")
    RETURN_NAMES = ("video_url", "video_path", "record_json")

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "task_id": ("STRING", {"default": ""}),
                "audio_id": ("STRING", {"default": ""}),
            },
            "optional": {
                "author": ("STRING", {"default": ""}),
                "domain_name": ("STRING", {"default": ""}),
                "poll_interval_s": ("FLOAT", {"default": 10.0, "min": 2.0, "max": 60.0}),
                "timeout_s": ("INT", {"default": 1800, "min": 60, "max": 7200}),
                "log": ("BOOLEAN", {"default": True}),
            },
        }

    def execute(
        self,
        task_id,
        audio_id,
        author="",
        domain_name="",
        poll_interval_s=10.0,
        timeout_s=1800,
        log=True,
    ):
        return run_suno_music_video(
            task_id=task_id,
            audio_id=audio_id,
            author=author,
            domain_name=domain_name,
            poll_interval_s=float(poll_interval_s),
            timeout_s=int(timeout_s),
            log=bool(log),
        )


class KIE_Suno_UploadCover:
    """Upload audio URL and generate a styled cover/transform (dual tracks)."""

    CATEGORY = "KIE/Audio/Suno"
    FUNCTION = "execute"
    RETURN_TYPES = ("AUDIO", "AUDIO", "STRING", "IMAGE", "IMAGE")
    RETURN_NAMES = ("audio_1", "audio_2", "record_json", "cover_1", "cover_2")

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "upload_url": ("STRING", {"default": ""}),
                "model": (list(SUNO_MODEL_OPTIONS), {"default": "V5"}),
                "prompt": ("STRING", {"multiline": True, "default": ""}),
            },
            "optional": {
                "custom_mode": ("BOOLEAN", {"default": False}),
                "instrumental": ("BOOLEAN", {"default": False}),
                "style": ("STRING", {"default": "Pop"}),
                "title": ("STRING", {"default": "Cover"}),
                "negative_tags": ("STRING", {"default": ""}),
                "persona_id": ("STRING", {"default": ""}),
                "vocal_gender": (["", "m", "f"], {"default": ""}),
                "poll_interval_s": ("FLOAT", {"default": 30.0, "min": 5.0, "max": 120.0}),
                "timeout_s": ("INT", {"default": 1800, "min": 60, "max": 7200}),
                "log": ("BOOLEAN", {"default": True}),
            },
        }

    def execute(
        self,
        upload_url,
        model="V5",
        prompt="",
        custom_mode=False,
        instrumental=False,
        style="Pop",
        title="Cover",
        negative_tags="",
        persona_id="",
        vocal_gender="",
        poll_interval_s=30.0,
        timeout_s=1800,
        log=True,
    ):
        return run_suno_upload_cover(
            upload_url=upload_url,
            model=model,
            custom_mode=bool(custom_mode),
            instrumental=bool(instrumental),
            prompt=prompt,
            style=style,
            title=title,
            negative_tags=negative_tags,
            persona_id=persona_id,
            vocal_gender=vocal_gender or None,
            poll_interval_s=float(poll_interval_s),
            timeout_s=int(timeout_s),
            log=bool(log),
        )



# ── Suno Replace / Upload-Extend / Add Instrumental ──────────────────────────
class KIE_Suno_ReplaceSection:
    """Replace a 6–60s segment inside existing music."""

    CATEGORY = "KIE/Audio/Suno"
    FUNCTION = "execute"
    RETURN_TYPES = ("AUDIO", "AUDIO", "STRING", "IMAGE", "IMAGE")
    RETURN_NAMES = ("audio_1", "audio_2", "record_json", "cover_1", "cover_2")

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "prompt": ("STRING", {"multiline": True, "default": ""}),
                "tags": ("STRING", {"default": "Pop"}),
                "title": ("STRING", {"default": ""}),
                "infill_start_s": ("FLOAT", {"default": 10.0, "min": 0.0, "max": 600.0, "step": 0.01}),
                "infill_end_s": ("FLOAT", {"default": 20.0, "min": 0.0, "max": 600.0, "step": 0.01}),
                "full_lyrics": ("STRING", {"multiline": True, "default": ""}),
            },
            "optional": {
                "task_id": ("STRING", {"default": ""}),
                "audio_id": ("STRING", {"default": ""}),
                "upload_url": ("STRING", {"default": ""}),
                "model": (list(SUNO_MODEL_OPTIONS), {"default": "V5"}),
                "negative_tags": ("STRING", {"default": ""}),
                "poll_interval_s": ("FLOAT", {"default": 30.0, "min": 5.0, "max": 120.0}),
                "timeout_s": ("INT", {"default": 1800, "min": 60, "max": 7200}),
                "log": ("BOOLEAN", {"default": True}),
            },
        }

    def execute(
        self,
        prompt,
        tags="Pop",
        title="",
        infill_start_s=10.0,
        infill_end_s=20.0,
        full_lyrics="",
        task_id="",
        audio_id="",
        upload_url="",
        model="V5",
        negative_tags="",
        poll_interval_s=30.0,
        timeout_s=1800,
        log=True,
    ):
        return run_suno_replace_section(
            prompt=prompt,
            tags=tags,
            title=title,
            infill_start_s=float(infill_start_s),
            infill_end_s=float(infill_end_s),
            full_lyrics=full_lyrics,
            task_id=task_id,
            audio_id=audio_id,
            upload_url=upload_url,
            model=model,
            negative_tags=negative_tags,
            poll_interval_s=float(poll_interval_s),
            timeout_s=int(timeout_s),
            log=bool(log),
        )


class KIE_Suno_UploadExtend:
    """Extend an uploaded audio URL while keeping style."""

    CATEGORY = "KIE/Audio/Suno"
    FUNCTION = "execute"
    RETURN_TYPES = ("AUDIO", "AUDIO", "STRING", "IMAGE", "IMAGE")
    RETURN_NAMES = ("audio_1", "audio_2", "record_json", "cover_1", "cover_2")

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "upload_url": ("STRING", {"default": ""}),
                "model": (list(SUNO_MODEL_OPTIONS), {"default": "V5"}),
                "continue_at": ("FLOAT", {"default": 60.0, "min": 0.0, "max": 600.0, "step": 0.5}),
            },
            "optional": {
                "default_param_flag": ("BOOLEAN", {"default": False}),
                "instrumental": ("BOOLEAN", {"default": False}),
                "prompt": ("STRING", {"multiline": True, "default": ""}),
                "style": ("STRING", {"default": "Pop"}),
                "title": ("STRING", {"default": "Extended"}),
                "negative_tags": ("STRING", {"default": ""}),
                "persona_id": ("STRING", {"default": ""}),
                "poll_interval_s": ("FLOAT", {"default": 30.0, "min": 5.0, "max": 120.0}),
                "timeout_s": ("INT", {"default": 1800, "min": 60, "max": 7200}),
                "log": ("BOOLEAN", {"default": True}),
            },
        }

    def execute(
        self,
        upload_url,
        model="V5",
        continue_at=60.0,
        default_param_flag=False,
        instrumental=False,
        prompt="",
        style="Pop",
        title="Extended",
        negative_tags="",
        persona_id="",
        poll_interval_s=30.0,
        timeout_s=1800,
        log=True,
    ):
        return run_suno_upload_extend(
            upload_url=upload_url,
            model=model,
            default_param_flag=bool(default_param_flag),
            continue_at=float(continue_at),
            instrumental=bool(instrumental),
            prompt=prompt,
            style=style,
            title=title,
            negative_tags=negative_tags,
            persona_id=persona_id,
            poll_interval_s=float(poll_interval_s),
            timeout_s=int(timeout_s),
            log=bool(log),
        )


class KIE_Suno_AddInstrumental:
    """Add instrumental accompaniment to uploaded audio."""

    CATEGORY = "KIE/Audio/Suno"
    FUNCTION = "execute"
    RETURN_TYPES = ("AUDIO", "AUDIO", "STRING", "IMAGE", "IMAGE")
    RETURN_NAMES = ("audio_1", "audio_2", "record_json", "cover_1", "cover_2")

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "upload_url": ("STRING", {"default": ""}),
                "title": ("STRING", {"default": ""}),
                "tags": ("STRING", {"default": "relaxing, piano"}),
                "model": (["V4_5PLUS", "V5", "V5_5"], {"default": "V5"}),
            },
            "optional": {
                "negative_tags": ("STRING", {"default": ""}),
                "vocal_gender": (["", "m", "f"], {"default": ""}),
                "style_weight": ("FLOAT", {"default": 0.65, "min": 0.0, "max": 1.0, "step": 0.01}),
                "weirdness_constraint": ("FLOAT", {"default": 0.5, "min": 0.0, "max": 1.0, "step": 0.01}),
                "audio_weight": ("FLOAT", {"default": 0.65, "min": 0.0, "max": 1.0, "step": 0.01}),
                "poll_interval_s": ("FLOAT", {"default": 30.0, "min": 5.0, "max": 120.0}),
                "timeout_s": ("INT", {"default": 1800, "min": 60, "max": 7200}),
                "log": ("BOOLEAN", {"default": True}),
            },
        }

    def execute(
        self,
        upload_url,
        title,
        tags="relaxing, piano",
        model="V5",
        negative_tags="",
        vocal_gender="",
        style_weight=0.65,
        weirdness_constraint=0.5,
        audio_weight=0.65,
        poll_interval_s=30.0,
        timeout_s=1800,
        log=True,
    ):
        return run_suno_add_instrumental(
            upload_url=upload_url,
            title=title,
            tags=tags,
            negative_tags=negative_tags,
            model=model,
            vocal_gender=vocal_gender or None,
            style_weight=float(style_weight),
            weirdness_constraint=float(weirdness_constraint),
            audio_weight=float(audio_weight),
            poll_interval_s=float(poll_interval_s),
            timeout_s=int(timeout_s),
            log=bool(log),
        )


# ── Registration ─────────────────────────────────────────────────────────────
NODE_CLASS_MAPPINGS = {
    "KIE_MiniMaxH3_T2V": KIE_MiniMaxH3_T2V,
    "KIE_MiniMaxH3_I2V": KIE_MiniMaxH3_I2V,
    "KIE_MiniMaxH3_R2V": KIE_MiniMaxH3_R2V,
    "KIE_Seedream5_Pro_T2I": KIE_Seedream5_Pro_T2I,
    "KIE_Seedream5_Pro_I2I": KIE_Seedream5_Pro_I2I,
    "KIE_Seedream5_Lite_T2I": KIE_Seedream5_Lite_T2I,
    "KIE_Seedream5_Lite_I2I": KIE_Seedream5_Lite_I2I,
    "KIE_NanoBanana2Lite_Image": KIE_NanoBanana2Lite_Image,
    "KIE_HappyHorse11_T2V": KIE_HappyHorse11_T2V,
    "KIE_HappyHorse11_I2V": KIE_HappyHorse11_I2V,
    "KIE_HappyHorse11_R2V": KIE_HappyHorse11_R2V,
    "KIE_HappyHorse_VideoEdit": KIE_HappyHorse_VideoEdit,
    "KIE_Kling3Turbo_T2V": KIE_Kling3Turbo_T2V,
    "KIE_Kling3Turbo_I2V": KIE_Kling3Turbo_I2V,
    "KIE_KlingAIAvatar": KIE_KlingAIAvatar,
    "KIE_Kling21Master_T2V": KIE_Kling21Master_T2V,
    "KIE_Kling21Master_I2V": KIE_Kling21Master_I2V,
    "KIE_Flux2_T2I": KIE_Flux2_T2I,
    "KIE_ZImage_T2I": KIE_ZImage_T2I,
    "KIE_GrokImagine_Upscale": KIE_GrokImagine_Upscale,
    "KIE_Suno_Extend": KIE_Suno_Extend,
    "KIE_Suno_Cover": KIE_Suno_Cover,
    "KIE_Suno_SeparateVocals": KIE_Suno_SeparateVocals,
    "KIE_Suno_MIDI": KIE_Suno_MIDI,
    "KIE_Suno_Persona": KIE_Suno_Persona,
    "KIE_ElevenLabs_TTS": KIE_ElevenLabs_TTS,
    "KIE_Suno_Mashup": KIE_Suno_Mashup,
    "KIE_Suno_AddVocals": KIE_Suno_AddVocals,
    "KIE_Suno_Lyrics": KIE_Suno_Lyrics,
    "KIE_Suno_ToWAV": KIE_Suno_ToWAV,
    "KIE_Suno_MusicVideo": KIE_Suno_MusicVideo,
    "KIE_Suno_UploadCover": KIE_Suno_UploadCover,
    "KIE_Suno_ReplaceSection": KIE_Suno_ReplaceSection,
    "KIE_Suno_UploadExtend": KIE_Suno_UploadExtend,
    "KIE_Suno_AddInstrumental": KIE_Suno_AddInstrumental,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "KIE_MiniMaxH3_T2V": "KIE MiniMax H3 Text-to-Video",
    "KIE_MiniMaxH3_I2V": "KIE MiniMax H3 Image-to-Video",
    "KIE_MiniMaxH3_R2V": "KIE MiniMax H3 Reference-to-Video",
    "KIE_Seedream5_Pro_T2I": "KIE Seedream 5.0 Pro Text-to-Image",
    "KIE_Seedream5_Pro_I2I": "KIE Seedream 5.0 Pro Image-to-Image",
    "KIE_Seedream5_Lite_T2I": "KIE Seedream 5.0 Lite Text-to-Image",
    "KIE_Seedream5_Lite_I2I": "KIE Seedream 5.0 Lite Image-to-Image",
    "KIE_NanoBanana2Lite_Image": "KIE Nano Banana 2 Lite",
    "KIE_HappyHorse11_T2V": "KIE HappyHorse 1.1 Text-to-Video",
    "KIE_HappyHorse11_I2V": "KIE HappyHorse 1.1 Image-to-Video",
    "KIE_HappyHorse11_R2V": "KIE HappyHorse 1.1 Reference-to-Video",
    "KIE_HappyHorse_VideoEdit": "KIE HappyHorse Video Edit",
    "KIE_Kling3Turbo_T2V": "KIE Kling 3 Turbo Text-to-Video",
    "KIE_Kling3Turbo_I2V": "KIE Kling 3 Turbo Image-to-Video",
    "KIE_KlingAIAvatar": "KIE Kling AI Avatar",
    "KIE_Kling21Master_T2V": "KIE Kling 2.1 Master Text-to-Video",
    "KIE_Kling21Master_I2V": "KIE Kling 2.1 Master Image-to-Video",
    "KIE_Flux2_T2I": "KIE Flux-2 Text-to-Image",
    "KIE_ZImage_T2I": "KIE Z-Image Text-to-Image",
    "KIE_GrokImagine_Upscale": "KIE Grok Imagine Upscale 1080p",
    "KIE_Suno_Extend": "KIE Suno Extend Music",
    "KIE_Suno_Cover": "KIE Suno Cover Images",
    "KIE_Suno_SeparateVocals": "KIE Suno Separate Vocals/Stems",
    "KIE_Suno_MIDI": "KIE Suno Generate MIDI",
    "KIE_Suno_Persona": "KIE Suno Generate Persona",
    "KIE_ElevenLabs_TTS": "KIE ElevenLabs TTS Multilingual v2",
    "KIE_Suno_Mashup": "KIE Suno Mashup",
    "KIE_Suno_AddVocals": "KIE Suno Add Vocals",
    "KIE_Suno_Lyrics": "KIE Suno Generate Lyrics",
    "KIE_Suno_ToWAV": "KIE Suno Convert to WAV",
    "KIE_Suno_MusicVideo": "KIE Suno Music Video",
    "KIE_Suno_UploadCover": "KIE Suno Upload & Cover",
    "KIE_Suno_ReplaceSection": "KIE Suno Replace Section",
    "KIE_Suno_UploadExtend": "KIE Suno Upload & Extend",
    "KIE_Suno_AddInstrumental": "KIE Suno Add Instrumental",
}
