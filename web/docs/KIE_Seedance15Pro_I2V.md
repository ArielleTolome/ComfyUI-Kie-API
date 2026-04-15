# KIE Seedance 1.5 Pro (I2V/T2V)

Generate video from a prompt using Seedance 1.5 Pro, with optional reference images.

## Inputs
- `prompt` (STRING, required): Prompt text (minimum 3 characters).
- `images` (IMAGE, optional): Reference image batch; up to 2 images are uploaded (extra images are ignored).
- `aspect_ratio` (COMBO, optional): `1:1`, `21:9`, `4:3`, `3:4`, `16:9`, `9:16` (default: `1:1`).
- `resolution` (COMBO, optional): `480p`, `720p` (default: `720p`).
- `duration` (COMBO, optional): `4`, `8`, `12` seconds (default: `8`).
- `fixed_lens` (BOOLEAN, optional): Lock camera lens behavior.
- `generate_audio` (BOOLEAN, optional): Enable audio generation.
- `log` (BOOLEAN, optional): Enable helper logging (default: `true`).

## Outputs
- `video` (VIDEO): SaveVideo-compatible ComfyUI video output.

## Notes
- No images connected = text-to-video mode.
- If images are connected, they are uploaded and sent as `input_urls`.
- Input enums are strict and validated before createTask submission.

## Pricing
- 480P: 4s: 7 credits ($0.035) no audio / 14 credits ($0.07) with audio; 8s: 14 ($0.07) / 28 ($0.14); 12s: 19 ($0.095) / 38 ($0.19)
- 720P: 4s: 14 ($0.07) / 28 ($0.14); 8s: 28 ($0.14) / 56 ($0.28); 12s: 42 ($0.21) / 84 ($0.42)
- 1080P: 4s: 30 ($0.15) / 60 ($0.30); 8s: 60 ($0.30) / 120 ($0.60); 12s: 90 ($0.45) / 180 ($0.90)

*1 credit ≈ $0.005 USD. High-tier top-ups include +10% bonus credits.*
