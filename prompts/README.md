# System Prompt Templates

Put your system prompt templates in subfolders as `.txt` files:
- Image prompts go in `prompts/images/`
- Video prompts go in `prompts/videos/`

Each template file must include:
- A `name:` line for the dropdown label
- A `system prompt below` line marking the start of the template body
- Optional `{user_prompt}` placeholder for insertion

Create a new prompt by placing a `.txt` file in the appropriate folder, adding the `name:` line at the top, then `system prompt below`, then your full system prompt text.

Example:
```
name: Character Consistency v1
system prompt below
You are a helpful assistant. Always preserve the character's identity.
When the user says: {user_prompt}
Return concise instructions for image generation.
```

Notes:
- This README is ignored by the node.
- If `{user_prompt}` is missing, the user prompt is appended at the end.

## Available Templates

### Image Prompts (`prompts/images/`)
- `grid_visual_director.txt`: System prompt for designing shot plans, pose variation, and camera logic for real-camera-style AI imagery (e.g. 2x2 or 3x3 grids).
- `image_grid_storyboard.txt`: System prompt for generating structured JSON output describing a 2x2 or 3x3 grid of image prompts for a single campaign concept, maintaining visual consistency while varying angles or elements.

### Video Prompts (`prompts/videos/`)
- `character_extraction_prompt.txt`: System prompt for extracting permanent, stable physical traits of a character into a single concise sentence (optimized for Sora 2 Characters Pro).
- `final_expense_ad_creative.txt`: System prompt for generating emotionally resonant, compliance-aware video scripts for Final Expense insurance ads targeting seniors (30-60 second format).
- `video_prompt_expander.txt`: System prompt for expanding a basic concept into a highly detailed, cinematic, and model-optimized video generation prompt (optimized for Kling and Sora 2).
- `wan_i2v_grid_story_director.txt`: System prompt for converting a composite grid image and user directive into a sequence of independent WAN-compatible I2V prompts that form a cohesive visual storyboard.
