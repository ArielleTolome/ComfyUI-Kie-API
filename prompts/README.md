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
- **grid_visual_director.txt**: A Visual Director and Shot Architect for real-camera-style AI imagery (e.g. designing a grid narrative, not isolated images).
- **image_grid_storyboard.txt**: Generates structured JSON output describing a grid of image prompts for a single campaign concept.

### Video Prompts (`prompts/videos/`)
- **wan_i2v_grid_story_director.txt**: WAN 2.1 / WAN 2.2 Image-to-Video (I2V) Grid Story Director for cohesive visual storyboards.
- **final_expense_ad_creative.txt**: Generates Final Expense insurance ad video scripts targeting seniors, optimized for a 30-60 second format.
- **video_prompt_expander.txt**: Expands a short concept into a detailed video generation prompt optimized for Kling and Sora 2.
- **character_extraction_prompt.txt**: Describes a character extracted via Sora 2 Characters Pro as a single concise sentence of stable traits.
