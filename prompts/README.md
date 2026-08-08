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
- **grid_visual_director.txt**: A Visual Director and Shot Architect for real-camera-style AI imagery. Designs shot plans, pose variation, camera logic, and editorial rhythm for a grid of images.
- **image_grid_storyboard.txt**: Generates structured JSON output describing a 2x2 or 3x3 grid of image prompts for a single campaign concept, maintaining consistency while varying each cell.

### Video Prompts (`prompts/videos/`)
- **wan_i2v_grid_story_director.txt**: WAN 2.1 / 2.2 Image-to-Video Grid Story Director. Converts a composite grid image and user directive into a sequence of WAN-compatible I2V prompts in JSON format.
- **final_expense_ad_creative.txt**: Generates Final Expense insurance ad video scripts. Guides the LLM to write emotionally resonant, compliance-aware scripts targeting seniors aged 50-85.
- **video_prompt_expander.txt**: Takes a short concept description and expands it into a detailed, model-optimized video generation prompt for Kling/Sora 2, including camera, lighting, and mood.
- **character_extraction_prompt.txt**: Extracts character traits from a description into a single concise sentence of stable traits (no camera/action directions) for use with the Sora 2 Characters Pro node.
