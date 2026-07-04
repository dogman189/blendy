# Blendy Agent Design

**Date:** 2026-07-04
**Status:** Approved Design
**Version:** 1.0

## Overview

Blendy is a Pinokio-managed AI agent that controls Blender's Video Sequence Editor (VSE) through natural language. It runs Ollama locally, provides a chat web UI, and lets the user edit footage and audio via Blender VSE's full Python API.

---

## Architecture

```
Browser (Web Chat UI)
       │ POST /api/chat
       ▼
Blendy Agent Server (FastAPI)
       │
       ├── Ollama Client ──▶ Ollama (Qwen3.5:9b, local)
       │                           │
       │                           ▼
       │                    Returns bpy Python code
       │
       ├── VSE Engine ──────▶ blender --background --python script.py
       │                           │
       │                           ▼
       │                    Blender VSE (portable install)
       │                    Updates project.blend
       │
       └── Project Manager ──▶ projects/{name}/project.blend
                              projects/{name}/media/
                              projects/{name}/renders/
```

### Components

1. **Blendy Agent Server** — FastAPI-based Python web server
2. **Ollama** — Local LLM inference (Qwen3.5:9b, already installed on machine)
3. **Blender** — Portable installation with VSE Python API
4. **Web Chat UI** — Browser-based chat interface for editing commands
5. **Pinokio Launcher** — install.js, start.js, reset.js, update.js, pinokio.js, pinokio.json

---

## Data Flow

1. User sends a natural language command via the web chat UI
2. Server sends the command + VSE function definitions to Ollama
3. Ollama returns structured bpy Python code
4. Server writes the code to a temp script file
5. Server executes: `blender --background project.blend --python temp_script.py`
6. Blender runs the VSE operations, saves the updated `.blend`
7. Server captures Blender output, returns status to the UI
8. UI displays results, user can download the `.blend` file

---

## VSE Operations

The agent has structured access to all Blender VSE operations via Ollama tool-calling:

### Strip Operations
- `add_video_strip(filepath, channel, frame_start)` — Add a video strip
- `add_audio_strip(filepath, channel, frame_start)` — Add an audio strip
- `add_image_strip(filepath, channel, frame_start, duration)` — Add an image strip
- `add_image_sequence(directory, files, channel, frame_start)` — Add an image sequence
- `add_text_strip(text, channel, frame_start, duration, font_size, color)` — Add a text strip
- `add_color_strip(color, channel, frame_start, duration)` — Add a solid color strip

### Editing Operations
- `cut_strip(strip_name, frame, type='SOFT', side='BOTH')` — Cut a strip
- `delete_strip(strip_name)` — Delete a strip
- `move_strip(strip_name, channel, frame_start)` — Move/reposition a strip
- `trim_strip(strip_name, offset_start, offset_end)` — Trim start/end of a strip
- `split_strip(strip_name, frame)` — Split a strip at a given frame
- `select_strip(strip_name)` — Select a strip for operations

### Transition / Effect Operations
- `add_crossfade(strip_a, strip_b, duration)` — Crossfade between strips
- `add_transition(type, strip_a, strip_b, channel, frame_start, duration)` — Wipe, gamma cross, etc.
- `add_speed_effect(strip_name, speed_factor)` — Change playback speed
- `add_adjustment_layer(channel, frame_start, duration)` — Adjustment layer
- `add_gaussian_blur(strip_name, size_x, size_y)` — Apply blur
- `add_glow(strip_name, threshold, size)` — Apply glow effect
- `add_color_mix(strip_a, strip_b, blend_mode)` — Color mix effect

### Audio Operations
- `set_volume(strip_name, volume)` — Set audio volume (0.0 to 1.0)
- `add_audio_fade(strip_name, fade_in_frames, fade_out_frames)` — Fade in/out
- `mute_strip(strip_name)` — Mute/unmute a strip

### Meta Operations
- `group_strips(strip_names, name)` — Group strips into a metastrip
- `ungroup_strips(meta_name)` — Separate a metastrip back into individual strips

### Project Operations
- `new_project(name)` — Create a new project
- `open_project(project_path)` — Open an existing project
- `save_project()` — Save current project
- `set_render_settings(resolution_x, resolution_y, fps, quality)` — Configure render
- `render_video(output_path, format)` — Render to video file

### Inspection Operations
- `get_timeline_info()` — List all strips, channels, frames
- `get_strip_info(strip_name)` — Get details about a strip
- `get_project_list()` — List saved projects

---

## Project & File Structure

```
/home/dogman/pinokio/api/blendy/
├── app/
│   ├── blender/                  # Portable Blender (downloaded by install.js)
│   │   └── blender              # Or blender.exe on Windows
│   └── agent/
│       ├── main.py               # FastAPI server entry point
│       ├── requirements.txt      # fastapi, uvicorn, ollama, python-multipart
│       ├── vse_engine.py         # Blender VSE execution engine
│       ├── vse_tools.py          # VSE tool definitions for Ollama
│       ├── ollama_client.py      # Ollama API client
│       ├── project_manager.py    # Project file management
│       ├── static/               # Web UI assets
│       │   ├── index.html        # Main chat interface
│       │   ├── style.css         # UI styling
│       │   └── app.js            # Frontend logic
│       └── templates/            # Jinja2 templates (if needed)
├── projects/                     # User projects
│   └── {project_name}/
│       ├── project.blend         # Blender project file
│       ├── media/                # Uploaded footage and audio
│       └── renders/              # Rendered video output
├── install.js                    # Pinokio: download Blender, set up deps
├── start.js                      # Pinokio: launch agent server
├── reset.js                      # Pinokio: wipe and reinstall
├── update.js                     # Pinokio: update scripts
├── pinokio.js                    # Dynamic Pinokio menu
├── pinokio.json                  # Metadata (title, description, icon)
└── README.md                     # Documentation
```

---

## Pinokio Launcher Scripts

### install.js
- Downloads Blender portable archive from blender.org
- Extracts Blender to `app/blender/`
- Installs Python dependencies for agent server
- Creates user directories: `projects/`, `projects/{name}/media/`, `projects/{name}/renders/`
- Uses `requires: { bundle: "ai" }` if GPU/CUDA support is needed

### start.js
- Launch the FastAPI agent server with `daemon: true`
- Server runs on `{{port}}` (next available port from Pinokio)
- Captures output URL via regex
- Sets `local.url` for the Pinokio menu

### reset.js
- Deletes `app/env` and `app/agent/__pycache__`
- Does NOT delete `projects/` to preserve user work

### update.js
- Pulls latest from git
- Re-runs dependency installation if needed

### pinokio.js
- Dynamic menu that shows:
  - "Install" when not installed
  - "Start" when installed but not running
  - "Open Web UI" + "Terminal" when running
  - "Update" and "Reset" when installed

---

## Web UI Design

The chat interface will have:
1. **Chat area** — Conversation with the agent, showing editing commands and results
2. **Media upload** — Drag-and-drop or file picker to upload footage/audio
3. **Project context** — Current project name and timeline summary
4. **Action buttons** — Save, Render, Download .blend, New Project
5. **Command suggestions** — Quick action buttons for common edits

---

## Ollama Integration

- **Model:** Qwen3.5:9b (already installed, has tool-calling capability)
- **Fallback:** User can pull other models via Ollama
- **System prompt:** Instructs the model to generate ONLY bpy Python code with VSE operations, with proper error handling
- **Tool definitions:** VSE operations defined as Ollama function tools for structured output

---

## Error Handling

1. **Blender crashes** — Server detects non-zero exit, retries with safer code
2. **Invalid bpy code** — Ollama gets error message back, re-generates corrected code
3. **Missing media files** — Agent informs user, suggests paths
4. **Blender not found** — Install script handles this, start.js checks before launching

---

## Limitations & Constraints

- Blender headless startup takes ~2-3 seconds per operation (not real-time preview)
- Each edit is a new Blender process (project state persists via .blend file)
- Model must be capable of generating correct bpy code (Qwen3.5 is tested for this)
- Large media files may take time to upload; local file paths are faster

---

## Future Enhancements (Not in v1)

- Real-time Blender daemon mode for faster iteration
- Timeline visualization in the web UI
- Multi-project management dashboard
- Batch processing / scriptable workflows
- Integration with AI video analysis (scene detection, transcription)
