# Blendy — AI-Powered Blender VSE Editor

**Edit video with natural language.** Blendy is an AI agent that controls Blender's Video Sequence Editor (VSE) through a chat interface. Tell it what you want to do — "add a crossfade between clips" or "speed up the last 30 seconds" — and Blendy handles the Blender Python scripting automatically.

## How It Works

```
 User (Browser UI)
       │
       ▼
  ┌─────────────┐     ┌─────────────┐     ┌─────────────────┐
  │  FastAPI     │────>│  Ollama     │────>│  Blender VSE    │
  │  (main.py)   │     │  (Qwen3.5)  │     │  (headless)     │
  │              │<────│              │<────│                  │
  │  - /api/chat │     │  Tool calls │     │  Python script   │
  │  - /api/*    │     │  + results  │     │  execution       │
  └─────────────┘     └─────────────┘     └─────────────────┘
       │
       ▼
  ┌─────────────┐
  │  Project    │
  │  Manager    │
  │  (stores    │
  │   .blend,   │
  │   media,    │
  │   renders)  │
  └─────────────┘
```

1. You type an editing command in the browser UI (e.g., "Add a video clip and fade in the audio").
2. FastAPI sends your message to Ollama (running Qwen3.5 locally).
3. Ollama returns tool calls — structured instructions like `add_video_strip` or `add_audio_fade`.
4. Blendy generates a Blender Python script from those tool calls and runs it headless.
5. Blender executes the edit and returns results.
6. Ollama summarizes what was done, and you see the response in the chat.

## Prerequisites

- **[Pinokio](https://pinokio.computer)** — one-click installer and launcher
- **[Ollama](https://ollama.com)** — local LLM runtime (installed via Pinokio)
- **Qwen3.5** model — pull it in Ollama:
  ```bash
  ollama pull qwen3.5:9b-q4_K_M
  ```
  (This is the default model. You can configure a different one in `app/agent/ollama_client.py`.)

## Installation (Pinokio)

1. Open Pinokio.
2. Go to **Discover** → search for **Blendy** → click **Install**.
3. Pinokio automatically:
   - Downloads a portable Blender 4.2 (Linux/macOS/Windows)
   - Creates a Python virtual environment
   - Installs Python dependencies (FastAPI, Ollama client, etc.)
4. When installation completes, click **Start**.

> **Manual install:** If you are not using Pinokio, see the [Manual Setup](#manual-setup) section below.

## Usage

### 1. Create a Project

In the sidebar, enter a project name and click **Create**. This creates a directory structure:

```
projects/<project-name>/
├── project.blend      # Blender project file
├── media/             # Uploaded media files
└── renders/           # Rendered output
```

### 2. Upload Media

Drag and drop video, audio, or image files onto the upload zone (or click to browse). Files are saved into the project's `media/` folder.

### 3. Chat Your Edits

Type editing commands in natural language. Examples:

| You say... | Blendy does... |
|---|---|
| "Add a video clip called intro.mp4 at the start" | `add_video_strip` on channel 1 |
| "Put background music on channel 2, fade it in over 24 frames" | `add_audio_strip` + `add_audio_fade` |
| "Add a title that says 'Hello World' for 2 seconds" | `add_text_strip` |
| "Crossfade between the two clips on channel 1" | `add_crossfade` |
| "Speed up the last clip to 2x" | `set_speed` |
| "Set resolution to 1920x1080 at 30fps" | `set_render_settings` |
| "Render the timeline" | `render_video` |

### 4. Review & Refine

Check the timeline by asking "What's on the timeline?" — Blendy calls `get_timeline_info` and reports the current strips.

## API Documentation

All endpoints are served at `http://127.0.0.1:<port>` (port is auto-assigned by Pinokio).

### Health Check

```bash
curl http://127.0.0.1:8000/health
```

```json
{
  "status": "ok",
  "app": "blendy",
  "ollama": true,
  "blender": true
}
```

### Chat with the Agent

```bash
curl -X POST http://127.0.0.1:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Add a text strip that says Hello on channel 1 at frame 1",
    "project": "my-project"
  }'
```

**Python:**
```python
import requests
r = requests.post("http://127.0.0.1:8000/api/chat", json={
    "message": "Add a text strip that says Hello on channel 1 at frame 1",
    "project": "my-project"
})
print(r.json())
```

**Response:**
```json
{
  "response": "Added a text strip 'Hello' at frame 1 on channel 1.",
  "tool_calls": [...],
  "current_project": "my-project"
}
```

### Create a Project

```bash
curl -X POST http://127.0.0.1:8000/api/projects \
  -H "Content-Type: application/json" \
  -d '{"name": "my-project"}'
```

**Python:**
```python
import requests
r = requests.post("http://127.0.0.1:8000/api/projects", json={"name": "my-project"})
print(r.json())
```

**Response:**
```json
{
  "name": "my-project",
  "path": "/path/to/projects/my-project",
  "blend_file": "/path/to/projects/my-project/project.blend"
}
```

### List Projects

```bash
curl http://127.0.0.1:8000/api/projects
```

**Python:**
```python
import requests
r = requests.get("http://127.0.0.1:8000/api/projects")
print(r.json())
```

**Response:**
```json
{
  "projects": [
    {"name": "my-project", "path": "...", "has_blend": true}
  ]
}
```

### Get Project Details

```bash
curl http://127.0.0.1:8000/api/projects/my-project
```

**Response:**
```json
{
  "name": "my-project",
  "path": "/path/to/projects/my-project",
  "blend_file": "/path/to/projects/my-project/project.blend",
  "media_dir": "/path/to/projects/my-project/media",
  "renders_dir": "/path/to/projects/my-project/renders"
}
```

### Upload Media

```bash
curl -X POST http://127.0.0.1:8000/api/upload/my-project \
  -F "file=@/path/to/video.mp4"
```

**Python:**
```python
import requests
with open("video.mp4", "rb") as f:
    r = requests.post(
        "http://127.0.0.1:8000/api/upload/my-project",
        files={"file": f}
    )
print(r.json())
```

**Response:**
```json
{
  "filename": "video.mp4",
  "path": "/path/to/projects/my-project/media/video.mp4",
  "size": 12345678
}
```

### Reset Conversation

```bash
curl -X POST http://127.0.0.1:8000/api/reset
```

**Response:**
```json
{
  "status": "ok"
}
```

## Available VSE Operations

Blendy exposes these Blender VSE operations via Ollama tool calling:

| Tool | Description |
|---|---|
| `add_video_strip` | Add a video strip to the timeline |
| `add_audio_strip` | Add an audio strip |
| `add_image_strip` | Add an image strip with duration |
| `add_text_strip` | Add a text overlay |
| `add_crossfade` | Crossfade transition between strips |
| `add_wipe_transition` | Wipe transition |
| `cut_strip` | Cut a strip at a specific frame |
| `delete_strip` | Remove a strip by name |
| `set_strip_volume` | Adjust audio volume (0.0–1.0) |
| `add_audio_fade` | Fade in/out audio with keyframes |
| `set_speed` | Change playback speed |
| `set_render_settings` | Configure resolution and FPS |
| `render_video` | Render the timeline to a file |
| `save_project` | Save the current .blend file |
| `get_timeline_info` | List all strips on the timeline |

## Project Structure

```
blendy/
├── app/
│   └── agent/              # Backend application
│       ├── main.py         # FastAPI server & routes
│       ├── ollama_client.py# Ollama chat & tool calling
│       ├── vse_engine.py   # Blender Python script generation
│       ├── vse_tools.py    # Tool definitions for Ollama
│       ├── project_manager.py # Project CRUD operations
│       ├── requirements.txt
│       └── static/         # Browser UI (HTML, CSS, JS)
│           ├── index.html
│           ├── style.css
│           └── app.js
├── install.js              # Pinokio installer script
├── start.js                # Pinokio launcher script
├── update.js               # Pinokio updater script
├── reset.js                # Pinokio reset script
├── pinokio.js              # Dynamic Pinokio menu generator
├── pinokio.json            # App metadata
├── projects/               # User project files (gitignored)
├── logs/                   # Runtime logs (gitignored)
└── README.md               # This file
```

## Troubleshooting

### "Ollama is not reachable"

- Make sure Ollama is installed and running (check Pinokio's Ollama launcher).
- Verify the Qwen3.5 model is pulled: `ollama list`
- The default model is `qwen3.5:9b-q4_K_M`. To use a different model, edit `app/agent/ollama_client.py`.

### "Blender not found"

- Run the **Install** script in Pinokio to download Blender.
- Blender 4.2 is downloaded to `app/blender/`. If you already have Blender installed, you can symlink it:
  ```bash
  ln -s /usr/local/bin/blender app/blender/blender
  ```

### "The chat says 'Tool execution failed'"

- Check the Pinokio **logs** folder (`logs/api/`) for detailed error output.
- Common issues:
  - File path not found — make sure you uploaded media first.
  - Blender Python error — the exact error is captured in the response.
  - Strip name incorrect — use `get_timeline_info` to verify strip names.

### "Port already in use"

Pinokio auto-assigns an available port. If you are running outside Pinokio, set the `BLENDY_PORT` environment variable:
```bash
BLENDY_PORT=8610 python app/agent/main.py
```

### "Reset my project"

Run the **Reset** script in Pinokio, which removes the virtual environment and Python cache. Then reinstall.

## Manual Setup

If you are not using Pinokio:

1. **Install Blender 4.2** from [blender.org](https://www.blender.org/download/).
2. **Create a symlink** so `app/blender/blender` points to your Blender binary:
   ```bash
   mkdir -p app/blender
   ln -s $(which blender) app/blender/blender
   ```
3. **Set up Python:**
   ```bash
   cd app/agent
   python -m venv env
   source env/bin/activate
   uv pip install -r requirements.txt
   ```
4. **Run the server:**
   ```bash
   BLENDY_PORT=8610 python main.py
   ```
5. Open `http://127.0.0.1:8610` in your browser.

## License

MIT
