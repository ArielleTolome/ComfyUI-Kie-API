# KIE Seedance V1 Pro Fast (I2V)

Convert a single reference image plus prompt into a short video clip using
ByteDance’s rapid Seedance V1 Pro image-to-video model.

---

## Inputs

- **Prompt**  
  Describe how the source image should animate.

- **Images**  
  ComfyUI image tensor batch. Only the first frame is uploaded.

- **Resolution**  
  Choose 720p for faster jobs or 1080p for higher quality.

- **Duration**  
  Output length (5s or 10s).

- **Log**  
  Enable console logging for troubleshooting.

---

## Outputs

- **VIDEO**  
  ComfyUI VIDEO output compatible with the SaveVideo node.

---

## Notes

- The reference image is uploaded temporarily to the KIE API.
- Credits are consumed per request. Monitor remaining credits with the provided node.
- Video rendering can take a minute or more depending on resolution and duration.
- This node uses internal defaults for polling/retries/timeouts (not exposed in the UI).

## Debugging
Visit https://kie.ai/logs to monitor job progress or retrieve outputs if the node times out.

## Pricing
- 720P: 16 credits ($0.080) for 5s / 36 credits ($0.180) for 10s
- 1080P: 36 credits ($0.180) for 5s / 72 credits ($0.360) for 10s

*1 credit ≈ $0.005 USD. High-tier top-ups include +10% bonus credits.*
