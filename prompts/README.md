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

### Images (`prompts/images/`)
- `grid_visual_director.txt` - Designs a shot plan and editorial rhythm for a grid of images based on physical references.
- `image_grid_storyboard.txt` - Outputs a structured JSON prompt grid describing different angles/variations of a single campaign concept.

### Videos (`prompts/videos/`)
- `wan_i2v_grid_story_director.txt` - Converts a composite grid image and directive into independent, cohesive WAN I2V prompts.
- `final_expense_ad_creative.txt` - Generates emotionally resonant, compliance-aware video scripts for Final Expense ads targeting seniors.
- `video_prompt_expander.txt` - Expands short concepts into rich, continuous-action prompts optimized for models like Kling and Sora 2.
- `character_extraction_prompt.txt` - Extracts stable, defining physical character traits into a single concise sentence for consistent character generation.
