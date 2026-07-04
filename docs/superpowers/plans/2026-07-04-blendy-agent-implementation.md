# Blendy Agent Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Pinokio-managed AI agent that controls Blender VSE via natural language, running on Ollama locally.

**Architecture:** FastAPI web server accepts chat commands → forwards to Ollama (Qwen3.5) with VSE function definitions → executes generated bpy code via headless Blender → returns `.blend` projects. Pinokio launcher manages install, start, reset, update lifecycle.

**Tech Stack:** Python 3.10+, FastAPI, Uvicorn, Ollama Python SDK, Blender 4.0+ (portable), Qwen3.5:9b (Ollama), JavaScript (Vanilla), Pinokio launcher framework

## Global Constraints

- All launcher scripts follow Pinokio example patterns from `/home/dogman/pinokio/prototype/system/examples/`
- Agent server runs on `127.0.0.1` with Pinokio-assigned `{{port}}`
- Blender runs headless: `blender --background --python script.py`
- All user-facing text in English
- Web UI must work without any build step (vanilla HTML/CSS/JS)
- Pinokio launcher files go in project root, agent code in `app/agent/`, Blender portable in `app/blender/`
- Projects saved to `projects/{name}/` with `project.blend`, `media/`, `renders/` subdirectories

---

## File Structure

```
/home/dogman/pinokio/api/blendy/
├── app/
│   ├── blender/                       # Portable Blender (created by install.js)
│   │   └── blender                    # Blender executable
│   └── agent/
│       ├── requirements.txt           # Python deps
│       ├── main.py                    # FastAPI server
│       ├── ollama_client.py           # Ollama API wrapper
│       ├── vse_tools.py               # VSE tool definitions for Ollama
│       ├── vse_engine.py              # Blender headless execution
│       ├── project_manager.py         # Project file management
│       └── static/
│           ├── index.html             # Chat UI
│           ├── style.css              # UI styles
│           └── app.js                 # Frontend logic
├── projects/                          # User projects (runtime data)
│   └── {name}/
│       ├── project.blend
│       ├── media/
│       └── renders/
├── install.js                         # Pinokio: download Blender, install deps
├── start.js                           # Pinokio: launch agent server
├── reset.js                           # Pinokio: wipe for clean reinstall
├── update.js                          # Pinokio: git pull + reinstall deps
├── pinokio.js                         # Dynamic menu
├── pinokio.json                       # Metadata
└── README.md                          # Documentation
```

---

### Task 1: Pinokio Project Scaffold

**Files:**
- Create: `pinokio.json`
- Create: `pinokio.js`
- Create: `install.js`

**Interfaces:**
- Consumes: Nothing (foundation task)
- Produces: `pinokio.json` metadata, `pinokio.js` dynamic menu that checks `info.exists("app/blender/blender")` and `info.running("start.js")`, `install.js` that downloads Blender 4.0+ portable

- [ ] **Step 1: Create pinokio.json**

Write `/home/dogman/pinokio/api/blendy/pinokio.json`:

```json
{
  "version": "7.0",
  "title": "Blendy",
  "description": "AI-powered Blender VSE editing agent — edit video with natural language, powered by Ollama",
  "icon": "icon.png",
  "platform": ["linux", "darwin", "win32"],
  "menu": []
}
```

- [ ] **Step 2: Create pinokio.js**

Write `/home/dogman/pinokio/api/blendy/pinokio.js` with dynamic menu states:
- If `install.js` is running: show "Installing..."
- If `app/blender/blender` exists AND `start.js` running: show "Open Web UI" (using `local.url`)
- If `app/blender/blender` exists AND `start.js` NOT running: show "Start", "Update", "Reset"
- If `app/blender/blender` does NOT exist: show "Install"

Uses `info.exists()`, `info.running()`, `info.local()` pattern from examples.

- [ ] **Step 3: Create install.js**

Write `/home/dogman/pinokio/api/blendy/install.js`:
1. Creates `app/` and `projects/` directories
2. Detects platform (linux/darwin/win32) using `{{platform}}`
3. Downloads Blender portable:
   - **Linux:** `wget https://download.blender.org/release/Blender4.0/blender-4.0.0-linux-x64.tar.xz` → extract to `app/blender/`
   - **macOS:** `curl -LO https://download.blender.org/release/Blender4.0/blender-4.0.0-macos-arm64.dmg` → mount and copy
   - **Windows:** Download `.zip` and extract
4. Creates Python venv at `app/env`
5. Installs agent deps: `uv pip install -r app/agent/requirements.txt`
6. Notifies user: "Blendy installed! Click 'Start' to launch."

Platform-check using `{{platform}}` Pinokio template variable.

```javascript
module.exports = {
  run: [
    {
      method: "shell.run",
      params: {
        message: "mkdir -p app projects"
      }
    },
    {
      method: "shell.run",
      params: {
        message: [
          "curl -#L https://download.blender.org/release/Blender4.2/blender-4.2.0-linux-x64.tar.xz -o blender.tar.xz",
          "tar -xf blender.tar.xz -C app/",
          "mv app/blender-* app/blender",
          "rm blender.tar.xz"
        ]
      }
    },
    {
      method: "shell.run",
      params: {
        venv: "env",
        path: "app/agent",
        message: [
          "uv pip install -r requirements.txt"
        ]
      }
    },
    {
      method: "notify",
      params: {
        html: "Blendy installed! Click 'Start' to launch."
      }
    }
  ]
}
```

- [ ] **Step 4: Create project directories**

Run: `mkdir -p projects`

- [ ] **Step 5: Commit**

```bash
git add pinokio.json pinokio.js install.js
git commit -m "feat: pinokio scaffold with install script"
```

---

### Task 2: Python Agent — Foundation

**Files:**
- Create: `app/agent/requirements.txt`
- Create: `app/agent/main.py` (FastAPI skeleton with health check and CORS)

**Interfaces:**
- Consumes: Nothing (foundation task)
- Produces: `requirements.txt` with all dependencies, `main.py` with FastAPI `app` and `/health` endpoint

- [ ] **Step 1: Write requirements.txt**

```txt
fastapi>=0.109.0
uvicorn[standard]>=0.27.0
ollama>=0.1.9
python-multipart>=0.0.6
aiofiles>=23.2.0
```

- [ ] **Step 2: Write main.py skeleton**

```python
import os
import sys
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

app = FastAPI(title="Blendy Agent", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Get project root (where pinokio.json lives)
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
PROJECTS_DIR = PROJECT_ROOT / "projects"
AGENT_DIR = PROJECT_ROOT / "app" / "agent"

# Mount static files for web UI
static_dir = AGENT_DIR / "static"
if static_dir.exists():
    app.mount("/", StaticFiles(directory=str(static_dir), html=True), name="static")


@app.get("/health")
async def health():
    return {"status": "ok", "app": "blendy"}


if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("BLENDY_PORT", 8000))
    uvicorn.run(app, host="127.0.0.1", port=port)
```

- [ ] **Step 3: Test server starts**

Run: `cd /home/dogman/pinokio/api/blendy && python app/agent/main.py &`
Expected: Server starts on port 8000
Verify: `curl http://127.0.0.1:8000/health` returns `{"status":"ok","app":"blendy"}`
Kill: `pkill -f "python app/agent/main.py"`

- [ ] **Step 4: Commit**

```bash
git add app/agent/requirements.txt app/agent/main.py
git commit -m "feat: agent server foundation with health endpoint"
```

---

### Task 3: Ollama Client & VSE Tool Definitions

**Files:**
- Create: `app/agent/ollama_client.py`
- Create: `app/agent/vse_tools.py`

**Interfaces:**
- Consumes: `main.py` foundation, Ollama running at `http://localhost:11434`
- Produces: `ollama_client.py` with `OllamaClient` class, `vse_tools.py` with `VSE_TOOLS` list and prompt template

- [ ] **Step 1: Write vse_tools.py**

Define Ollama function tools for ALL VSE operations as a list of tool dicts that describe the operations the model can request:

```python
# All VSE operation tool definitions for Ollama function calling
# Each tool has: type, function.name, function.description, function.parameters

VSE_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "add_video_strip",
            "description": "Add a video strip to the timeline",
            "parameters": {
                "type": "object",
                "properties": {
                    "filepath": {"type": "string", "description": "Absolute path to video file"},
                    "channel": {"type": "integer", "description": "Channel number (1-128)"},
                    "frame_start": {"type": "integer", "description": "Start frame"},
                },
                "required": ["filepath", "channel", "frame_start"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "add_audio_strip",
            "description": "Add an audio strip to the timeline",
            "parameters": {
                "type": "object",
                "properties": {
                    "filepath": {"type": "string", "description": "Absolute path to audio file"},
                    "channel": {"type": "integer", "description": "Channel number (1-128)"},
                    "frame_start": {"type": "integer", "description": "Start frame"},
                },
                "required": ["filepath", "channel", "frame_start"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "add_image_strip",
            "description": "Add an image strip with a specific duration",
            "parameters": {
                "type": "object",
                "properties": {
                    "filepath": {"type": "string", "description": "Absolute path to image file"},
                    "channel": {"type": "integer", "description": "Channel number (1-128)"},
                    "frame_start": {"type": "integer", "description": "Start frame"},
                    "duration": {"type": "integer", "description": "Duration in frames"}
                },
                "required": ["filepath", "channel", "frame_start", "duration"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "add_text_strip",
            "description": "Add a text strip to the timeline",
            "parameters": {
                "type": "object",
                "properties": {
                    "text": {"type": "string", "description": "Text content to display"},
                    "channel": {"type": "integer", "description": "Channel number (1-128)"},
                    "frame_start": {"type": "integer", "description": "Start frame"},
                    "duration": {"type": "integer", "description": "Duration in frames"},
                    "font_size": {"type": "integer", "description": "Font size (default 48)"}
                },
                "required": ["text", "channel", "frame_start", "duration"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "add_crossfade",
            "description": "Add a crossfade transition between two strips on different channels",
            "parameters": {
                "type": "object",
                "properties": {
                    "channel": {"type": "integer", "description": "Channel for the effect strip"},
                    "frame_start": {"type": "integer", "description": "Start frame of the crossfade"},
                    "duration": {"type": "integer", "description": "Duration of crossfade in frames"}
                },
                "required": ["channel", "frame_start", "duration"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "add_wipe_transition",
            "description": "Add a wipe transition between two strips",
            "parameters": {
                "type": "object",
                "properties": {
                    "channel": {"type": "integer", "description": "Channel for the effect strip"},
                    "frame_start": {"type": "integer", "description": "Start frame"},
                    "duration": {"type": "integer", "description": "Duration in frames"}
                },
                "required": ["channel", "frame_start", "duration"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "cut_strip",
            "description": "Cut a strip at a specific frame (soft or hard cut)",
            "parameters": {
                "type": "object",
                "properties": {
                    "strip_name": {"type": "string", "description": "Name of the strip to cut"},
                    "frame": {"type": "integer", "description": "Frame position to cut at"},
                    "cut_type": {"type": "string", "enum": ["SOFT", "HARD"], "description": "SOFT (default) or HARD cut"}
                },
                "required": ["strip_name", "frame"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "delete_strip",
            "description": "Delete a strip by name",
            "parameters": {
                "type": "object",
                "properties": {
                    "strip_name": {"type": "string", "description": "Name of the strip to delete"}
                },
                "required": ["strip_name"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "set_strip_volume",
            "description": "Set volume level of an audio strip",
            "parameters": {
                "type": "object",
                "properties": {
                    "strip_name": {"type": "string", "description": "Name of the audio strip"},
                    "volume": {"type": "number", "description": "Volume level 0.0 (silent) to 1.0 (full)"}
                },
                "required": ["strip_name", "volume"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "add_audio_fade",
            "description": "Add fade in/out to an audio strip using keyframes",
            "parameters": {
                "type": "object",
                "properties": {
                    "strip_name": {"type": "string", "description": "Name of the audio strip"},
                    "fade_in_frames": {"type": "integer", "description": "Fade in duration in frames (0 for none)"},
                    "fade_out_frames": {"type": "integer", "description": "Fade out duration in frames (0 for none)"}
                },
                "required": ["strip_name", "fade_in_frames", "fade_out_frames"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "set_speed",
            "description": "Change playback speed of a strip using a speed effect",
            "parameters": {
                "type": "object",
                "properties": {
                    "strip_name": {"type": "string", "description": "Name of the strip"},
                    "speed_factor": {"type": "number", "description": "Speed multiplier (e.g., 2.0 = 2x, 0.5 = half speed)"}
                },
                "required": ["strip_name", "speed_factor"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "set_render_settings",
            "description": "Configure render output settings",
            "parameters": {
                "type": "object",
                "properties": {
                    "resolution_x": {"type": "integer", "description": "Width in pixels (e.g., 1920)"},
                    "resolution_y": {"type": "integer", "description": "Height in pixels (e.g., 1080)"},
                    "fps": {"type": "integer", "description": "Frames per second (e.g., 24, 30)"}
                },
                "required": ["resolution_x", "resolution_y", "fps"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "render_video",
            "description": "Render the timeline to a video file",
            "parameters": {
                "type": "object",
                "properties": {
                    "output_path": {"type": "string", "description": "Absolute path for the output video file"}
                },
                "required": ["output_path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "save_project",
            "description": "Save the current Blender project to a .blend file",
            "parameters": {
                "type": "object",
                "properties": {
                    "filepath": {"type": "string", "description": "Absolute path to save the .blend file"}
                },
                "required": ["filepath"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_timeline_info",
            "description": "Get information about all strips on the current timeline",
            "parameters": {
                "type": "object",
                "properties": {}
            }
        }
    },
]

VSE_SYSTEM_PROMPT = """You are a Blender VSE (Video Sequence Editor) expert. You control Blender's video editor through Python.

You have access to VSE editing functions. When the user describes an editing task:

1. Call the appropriate functions to build the edit
2. Use proper frame calculations (assume 24fps unless specified)
3. Call functions in the correct order (add strips first, then effects)
4. For media files, use the absolute paths the user provides

Respond naturally to the user after executing each operation. Be concise about what you did.

IMPORTANT: Always call `save_project` after making changes so the project is preserved.
"""


def get_vse_tools():
    """Return the list of VSE tool definitions for Ollama."""
    return VSE_TOOLS


def get_system_prompt():
    """Return the VSE system prompt."""
    return VSE_SYSTEM_PROMPT
```

- [ ] **Step 2: Write ollama_client.py**

```python
import json
import ollama
from typing import Optional
from . import vse_tools


class OllamaClient:
    """Client for communicating with local Ollama instance."""

    def __init__(self, model: str = "qwen3.5:9b-q4_K_M"):
        self.model = model
        self.tools = vse_tools.get_vse_tools()
        self.system_prompt = vse_tools.get_system_prompt()
        self.messages = [{"role": "system", "content": self.system_prompt}]

    def reset_conversation(self):
        self.messages = [{"role": "system", "content": self.system_prompt}]

    def send_message(self, user_message: str) -> dict:
        """Send a message to Ollama, get back function calls or text response."""
        self.messages.append({"role": "user", "content": user_message})

        response = ollama.chat(
            model=self.model,
            messages=self.messages,
            tools=self.tools,
        )

        reply = response["message"]
        self.messages.append(reply)

        return {
            "content": reply.get("content", ""),
            "tool_calls": reply.get("tool_calls", []),
        }

    def add_result(self, tool_call_id: str, result: str):
        """Add the result of a tool execution back to the conversation."""
        self.messages.append({
            "role": "tool",
            "content": result,
            "tool_call_id": tool_call_id,
        })

    def get_conversation_history(self) -> list:
        """Get the full conversation history."""
        return self.messages
```

- [ ] **Step 3: Test Ollama client**

Create a quick test script or run in Python:
```python
import sys
sys.path.insert(0, "app/agent")
from ollama_client import OllamaClient
client = OllamaClient()
result = client.send_message("Say hello")
print(result)
```
Expected: Returns a chat response from Qwen3.5.

- [ ] **Step 4: Commit**

```bash
git add app/agent/vse_tools.py app/agent/ollama_client.py
git commit -m "feat: ollama client and VSE tool definitions"
```

---

### Task 4: Blender VSE Execution Engine

**Files:**
- Create: `app/agent/vse_engine.py`

**Interfaces:**
- Consumes: Tool call dicts from Ollama (function name + arguments)
- Produces: Python scripts that run via `blender --background --python script.py`, returns execution results

- [ ] **Step 1: Write vse_engine.py**

```python
import os
import json
import subprocess
import tempfile
from pathlib import Path
from typing import Optional


class VSEEngine:
    """Executes VSE operations by generating and running Blender Python scripts."""

    def __init__(self, blender_path: str, projects_dir: str):
        self.blender_path = blender_path
        self.projects_dir = Path(projects_dir)

    def execute_tool_calls(self, tool_calls: list, project_blend: Optional[str] = None) -> list:
        """Execute a list of Ollama tool calls in Blender headless mode.
        
        Returns list of dicts with tool_call_id and result for each call.
        """
        if not tool_calls:
            return []

        # Generate a single Blender Python script that executes all tool calls
        script = self._generate_script(tool_calls, project_blend)

        # Write script to temp file
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".py", delete=False, prefix="blendy_"
        ) as f:
            script_path = f.name
            f.write(script)

        try:
            # Build command
            cmd = [self.blender_path, "--background"]
            if project_blend and os.path.exists(project_blend):
                cmd.append(project_blend)
            cmd.extend(["--python", script_path])

            # Run Blender
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=120,
            )

            # Parse results from stdout (wrapped in BLENDY_RESULT: markers)
            results = self._parse_results(result.stdout, tool_calls)

            if result.returncode != 0:
                error_msg = result.stderr[:2000] if result.stderr else "Unknown error"
                if not results:
                    results = [{
                        "tool_call_id": tc.get("id", ""),
                        "result": json.dumps({"error": error_msg}),
                    } for tc in tool_calls]

            return results

        finally:
            os.unlink(script_path)

    def _generate_script(self, tool_calls: list, project_blend: Optional[str] = None) -> str:
        """Generate a Blender Python script that executes the tool calls."""
        lines = [
            '"""Blendy VSE execution script - auto-generated."""',
            "import bpy",
            "import json",
            "import sys",
            "",
            "results = []",
            "",
            "# Initialize sequence editor if needed",
            "scene = bpy.context.scene",
            "if not scene.sequence_editor:",
            "    scene.sequence_editor_create()",
            "sequences = scene.sequence_editor.sequences",
            "",
        ]

        for i, tc in enumerate(tool_calls):
            fn_name = tc["function"]["name"]
            args = json.loads(tc["function"]["arguments"])
            args_repr = json.dumps(args)
            tool_id = tc.get("id", f"call_{i}")

            lines.append(f"# Tool call {i}: {fn_name}")
            lines.append(f"try:")
            lines.append(f"    result = _exec_{fn_name}(sequences, scene, {args_repr})")
            lines.append(f'    results.append({{"tool_call_id": "{tool_id}", "result": json.dumps(result)}})')
            lines.append(f"except Exception as e:")
            lines.append(f'    results.append({{"tool_call_id": "{tool_id}", "result": json.dumps({{"error": str(e)}})}})')
            lines.append("")

        # Save project if one was loaded
        if project_blend:
            lines.append(f'save_path = r"{project_blend}"')
            lines.append("bpy.ops.wm.save_as_mainfile(filepath=save_path)")

        # Output results
        lines.append('print("BLENDY_RESULT_START")')
        lines.append("print(json.dumps(results))")
        lines.append('print("BLENDY_RESULT_END")')

        # Generate the execution functions
        lines.extend(self._generate_function_defs())

        return "\n".join(lines)

    def _generate_function_defs(self) -> list:
        """Generate the _exec_* function definitions for each tool."""
        funcs = []

        funcs.append("""def _exec_add_video_strip(sequences, scene, args):
    strip = sequences.new_movie(
        name=args.get("name", os.path.basename(args["filepath"])),
        filepath=args["filepath"],
        channel=args["channel"],
        frame_start=args["frame_start"],
    )
    return {"name": strip.name, "frame_start": strip.frame_start, "frame_final_end": strip.frame_final_end}
""")

        funcs.append("""def _exec_add_audio_strip(sequences, scene, args):
    strip = sequences.new_sound(
        name=args.get("name", os.path.basename(args["filepath"])),
        filepath=args["filepath"],
        channel=args["channel"],
        frame_start=args["frame_start"],
    )
    return {"name": strip.name, "frame_start": strip.frame_start, "frame_final_end": strip.frame_final_end}
""")

        funcs.append("""def _exec_add_image_strip(sequences, scene, args):
    strip = sequences.new_image(
        name=args.get("name", os.path.basename(args["filepath"])),
        filepath=args["filepath"],
        channel=args["channel"],
        frame_start=args["frame_start"],
    )
    strip.frame_final_duration = args.get("duration", 24)
    return {"name": strip.name, "frame_start": strip.frame_start, "duration": strip.frame_final_duration}
""")

        funcs.append("""def _exec_add_text_strip(sequences, scene, args):
    bpy.ops.sequencer.effect_strip_add(
        type='TEXT',
        channel=args["channel"],
        frame_start=args["frame_start"],
        frame_end=args["frame_start"] + args["duration"],
    )
    text_strip = sequences[-1]
    text_strip.text = args["text"]
    if "font_size" in args:
        text_strip.font_size = args["font_size"]
    return {"name": text_strip.name, "text": text_strip.text}
""")

        funcs.append("""def _exec_add_crossfade(sequences, scene, args):
    bpy.ops.sequencer.effect_strip_add(
        type='CROSS',
        channel=args["channel"],
        frame_start=args["frame_start"],
        frame_end=args["frame_start"] + args["duration"],
    )
    return {"name": sequences[-1].name, "type": "CROSS", "duration": args["duration"]}
""")

        funcs.append("""def _exec_add_wipe_transition(sequences, scene, args):
    bpy.ops.sequencer.effect_strip_add(
        type='WIPE',
        channel=args["channel"],
        frame_start=args["frame_start"],
        frame_end=args["frame_start"] + args["duration"],
    )
    return {"name": sequences[-1].name, "type": "WIPE", "duration": args["duration"]}
""")

        funcs.append("""def _exec_cut_strip(sequences, scene, args):
    strip = sequences.get(args["strip_name"])
    if not strip:
        raise ValueError(f"Strip '{args['strip_name']}' not found")
    scene.frame_current = args["frame"]
    bpy.ops.sequencer.select_all_toggle()
    strip.select = True
    bpy.ops.sequencer.cut(frame=args["frame"], type=args.get("cut_type", "SOFT"), side="BOTH")
    return {"strip": args["strip_name"], "cut_at_frame": args["frame"]}
""")

        funcs.append("""def _exec_delete_strip(sequences, scene, args):
    strip = sequences.get(args["strip_name"])
    if not strip:
        raise ValueError(f"Strip '{args['strip_name']}' not found")
    sequences.remove(strip)
    return {"deleted": args["strip_name"]}
""")

        funcs.append("""def _exec_set_strip_volume(sequences, scene, args):
    strip = sequences.get(args["strip_name"])
    if not strip:
        raise ValueError(f"Strip '{args['strip_name']}' not found")
    strip.volume = args["volume"]
    return {"strip": args["strip_name"], "volume": args["volume"]}
""")

        funcs.append("""def _exec_add_audio_fade(sequences, scene, args):
    strip = sequences.get(args["strip_name"])
    if not strip:
        raise ValueError(f"Strip '{args['strip_name']}' not found")
    if args["fade_in_frames"] > 0:
        strip.volume = 0.0
        strip.keyframe_insert(data_path="volume", frame=strip.frame_final_start)
        strip.volume = 1.0
        strip.keyframe_insert(data_path="volume", frame=strip.frame_final_start + args["fade_in_frames"])
    if args["fade_out_frames"] > 0:
        strip.volume = 1.0
        strip.keyframe_insert(data_path="volume", frame=strip.frame_final_end - args["fade_out_frames"])
        strip.volume = 0.0
        strip.keyframe_insert(data_path="volume", frame=strip.frame_final_end)
    return {"strip": args["strip_name"], "fade_in": args["fade_in_frames"], "fade_out": args["fade_out_frames"]}
""")

        funcs.append("""def _exec_set_speed(sequences, scene, args):
    strip = sequences.get(args["strip_name"])
    if not strip:
        raise ValueError(f"Strip '{args['strip_name']}' not found")
    bpy.ops.sequencer.select_all_toggle()
    strip.select = True
    bpy.ops.sequencer.effect_strip_add(type='SPEED', channel=strip.channel + 1, frame_start=strip.frame_final_start, frame_end=strip.frame_final_end)
    speed_strip = sequences[-1]
    speed_strip.speed_factor = args["speed_factor"]
    return {"strip": args["strip_name"], "speed_factor": args["speed_factor"]}
""")

        funcs.append("""def _exec_set_render_settings(sequences, scene, args):
    scene.render.resolution_x = args["resolution_x"]
    scene.render.resolution_y = args["resolution_y"]
    scene.render.fps = args["fps"]
    return {"resolution": f"{args['resolution_x']}x{args['resolution_y']}", "fps": args["fps"]}
""")

        funcs.append("""def _exec_render_video(sequences, scene, args):
    scene.render.filepath = args["output_path"]
    bpy.ops.render.render(animation=True)
    return {"rendered_to": args["output_path"]}
""")

        funcs.append("""def _exec_save_project(sequences, scene, args):
    bpy.ops.wm.save_as_mainfile(filepath=args["filepath"])
    return {"saved_to": args["filepath"]}
""")

        funcs.append("""def _exec_get_timeline_info(sequences, scene, args):
    strips_info = []
    for s in sequences:
        strips_info.append({
            "name": s.name,
            "type": s.type,
            "channel": s.channel,
            "frame_start": s.frame_final_start,
            "frame_end": s.frame_final_end,
            "duration": s.frame_final_duration,
        })
    return {"strips": strips_info, "frame_start": scene.frame_start, "frame_end": scene.frame_end, "fps": scene.render.fps}
""")

        return funcs

    def _parse_results(self, stdout: str, tool_calls: list) -> list:
        """Parse BLENDY_RESULT markers from Blender stdout."""
        import re
        match = re.search(r"BLENDY_RESULT_START\n(.+?)\nBLENDY_RESULT_END", stdout, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError:
                pass
        # Fallback: return empty results with raw stdout
        return [{
            "tool_call_id": tc.get("id", ""),
            "result": json.dumps({"raw_output": stdout[:2000]}),
        } for tc in tool_calls]
```

- [ ] **Step 2: Verify the engine generates valid Blender scripts**

Run a Python check that the script generation works:
```python
import sys
sys.path.insert(0, "app/agent")
from vse_engine import VSEEngine
engine = VSEEngine("/fake/path", "/fake/projects")
tool_calls = [{"id": "test1", "function": {"name": "get_timeline_info", "arguments": "{}"}}]
script = engine._generate_script(tool_calls, None)
print(script[:500])
```
Expected: Generates valid Python with bpy calls.

- [ ] **Step 3: Commit**

```bash
git add app/agent/vse_engine.py
git commit -m "feat: blender VSE execution engine"
```

---

### Task 5: Project Manager

**Files:**
- Create: `app/agent/project_manager.py`

**Interfaces:**
- Consumes: `PROJECT_ROOT` path
- Produces: `ProjectManager` class with `create_project()`, `get_project()`, `list_projects()`, `save_media()` methods

- [ ] **Step 1: Write project_manager.py**

```python
import os
import shutil
from pathlib import Path
from typing import Optional


class ProjectManager:
    """Manages editing projects with .blend files and media assets."""

    def __init__(self, projects_dir: str):
        self.projects_dir = Path(projects_dir)
        self.projects_dir.mkdir(parents=True, exist_ok=True)
        self.current_project: Optional[str] = None

    def create_project(self, name: str) -> dict:
        """Create a new project directory structure."""
        project_path = self.projects_dir / name
        if project_path.exists():
            return {"error": f"Project '{name}' already exists"}

        project_path.mkdir(parents=True)
        (project_path / "media").mkdir()
        (project_path / "renders").mkdir()

        self.current_project = name
        return {
            "name": name,
            "path": str(project_path),
            "blend_file": str(project_path / "project.blend"),
        }

    def get_project(self, name: str) -> Optional[dict]:
        """Get project info if it exists."""
        project_path = self.projects_dir / name
        if not project_path.exists():
            return None

        blend_file = project_path / "project.blend"
        return {
            "name": name,
            "path": str(project_path),
            "blend_file": str(blend_file) if blend_file.exists() else None,
            "media_dir": str(project_path / "media"),
            "renders_dir": str(project_path / "renders"),
        }

    def list_projects(self) -> list:
        """List all available projects."""
        projects = []
        if self.projects_dir.exists():
            for item in self.projects_dir.iterdir():
                if item.is_dir():
                    blend = item / "project.blend"
                    projects.append({
                        "name": item.name,
                        "path": str(item),
                        "has_blend": blend.exists(),
                    })
        return projects

    def save_media(self, project_name: str, filename: str, content: bytes) -> dict:
        """Save an uploaded media file to the project."""
        media_dir = self.projects_dir / project_name / "media"
        media_dir.mkdir(parents=True, exist_ok=True)

        filepath = media_dir / filename
        with open(filepath, "wb") as f:
            f.write(content)

        return {
            "filename": filename,
            "path": str(filepath),
            "size": len(content),
        }

    def get_project_blend_path(self, name: Optional[str] = None) -> Optional[str]:
        """Get the .blend file path for a project."""
        name = name or self.current_project
        if not name:
            return None
        project = self.get_project(name)
        return project["blend_file"] if project else None
```

- [ ] **Step 2: Quick verification**

```python
import sys, tempfile
sys.path.insert(0, "app/agent")
from project_manager import ProjectManager
pm = ProjectManager(tempfile.mkdtemp())
result = pm.create_project("test_project")
print(result["name"])
assert pm.list_projects()[0]["name"] == "test_project"
print("Project manager works")
```

- [ ] **Step 3: Commit**

```bash
git add app/agent/project_manager.py
git commit -m "feat: project manager for blend files and media"
```

---

### Task 6: FastAPI Routes — Chat & Upload API

**Files:**
- Modify: `app/agent/main.py` (add routes)

**Interfaces:**
- Consumes: `ollama_client.py`, `vse_engine.py`, `project_manager.py`
- Produces: POST `/api/chat`, POST `/api/projects`, POST `/api/upload`, GET `/api/projects`, GET `/api/projects/{name}`

- [ ] **Step 1: Rewrite main.py with full routes**

Replace `app/agent/main.py` with the complete server. Add all API endpoints and wire up the components:

```python
import os
import json
import sys
from pathlib import Path
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import Optional

from ollama_client import OllamaClient
from vse_engine import VSEEngine
from project_manager import ProjectManager

app = FastAPI(title="Blendy Agent", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Paths
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
PROJECTS_DIR = PROJECT_ROOT / "projects"
AGENT_DIR = PROJECT_ROOT / "app" / "agent"
BLENDER_PATH = str(PROJECT_ROOT / "app" / "blender" / "blender")

# Initialize components
ollama_client = OllamaClient()
vse_engine = VSEEngine(BLENDER_PATH, str(PROJECTS_DIR))
project_manager = ProjectManager(str(PROJECTS_DIR))


class ChatRequest(BaseModel):
    message: str
    project: Optional[str] = None


class CreateProjectRequest(BaseModel):
    name: str


@app.get("/health")
async def health():
    ollama_ok = False
    try:
        import ollama
        ollama.list()
        ollama_ok = True
    except Exception:
        pass
    return {
        "status": "ok",
        "app": "blendy",
        "ollama": ollama_ok,
        "blender": os.path.exists(BLENDER_PATH),
    }


@app.post("/api/chat")
async def chat(req: ChatRequest):
    """Send a natural language editing command to the agent."""
    # Ensure project context
    if req.project:
        project_manager.current_project = req.project

    # Send to Ollama
    response = ollama_client.send_message(req.message)
    tool_calls = response.get("tool_calls", [])

    if tool_calls:
        # Get current project blend file
        project_blend = None
        if project_manager.current_project:
            project_blend = project_manager.get_project_blend_path()

        # Execute in Blender
        results = vse_engine.execute_tool_calls(tool_calls, project_blend)

        # Feed results back to Ollama
        for r in results:
            ollama_client.add_result(r["tool_call_id"], r["result"])

        # Get final response from Ollama
        final = ollama_client.send_message(
            "Summarize what was done based on the tool results."
        )
        text_response = final.get("content", "Done.")
    else:
        text_response = response.get("content", "")

    return {
        "response": text_response,
        "tool_calls": tool_calls if tool_calls else None,
        "current_project": project_manager.current_project,
    }


@app.post("/api/projects")
async def create_project(req: CreateProjectRequest):
    """Create a new editing project."""
    result = project_manager.create_project(req.name)
    if "error" in result:
        raise HTTPException(400, result["error"])
    ollama_client.reset_conversation()
    return result


@app.get("/api/projects")
async def list_projects():
    """List all projects."""
    return {"projects": project_manager.list_projects()}


@app.get("/api/projects/{name}")
async def get_project(name: str):
    """Get project details."""
    project = project_manager.get_project(name)
    if not project:
        raise HTTPException(404, f"Project '{name}' not found")
    return project


@app.post("/api/upload/{project_name}")
async def upload_media(
    project_name: str,
    file: UploadFile = File(...),
):
    """Upload a media file to a project."""
    content = await file.read()
    result = project_manager.save_media(project_name, file.filename, content)
    return result


@app.post("/api/reset")
async def reset_conversation():
    """Reset the AI conversation context."""
    ollama_client.reset_conversation()
    return {"status": "ok"}


# Mount static files for web UI
static_dir = AGENT_DIR / "static"
if static_dir.exists():
    app.mount("/", StaticFiles(directory=str(static_dir), html=True), name="static")


if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("BLENDY_PORT", 8000))
    uvicorn.run(app, host="127.0.0.1", port=port)
```

- [ ] **Step 2: Test the server compiles**

Run: `python -c "import sys; sys.path.insert(0, 'app/agent'); from main import app; print('Server module loads OK')"`
Expected: No import errors

- [ ] **Step 3: Commit**

```bash
git add app/agent/main.py
git commit -m "feat: FastAPI routes for chat, projects, and upload"
```

---

### Task 7: Web Chat UI

**Files:**
- Create: `app/agent/static/index.html`
- Create: `app/agent/static/style.css`
- Create: `app/agent/static/app.js`

**Interfaces:**
- Consumes: POST `/api/chat`, POST `/api/projects`, GET `/api/projects`, POST `/api/upload/{name}`, GET `/health`

- [ ] **Step 1: Write index.html**

```html
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Blendy — AI Video Editor</title>
    <link rel="stylesheet" href="/style.css">
</head>
<body>
    <div id="app">
        <aside id="sidebar">
            <div class="sidebar-header">
                <h1>🎬 Blendy</h1>
                <p class="subtitle">AI Video Editor</p>
            </div>
            <div class="project-section">
                <h3>Project</h3>
                <select id="project-select">
                    <option value="">Select project...</option>
                </select>
                <div class="project-actions">
                    <input type="text" id="new-project-name" placeholder="New project name">
                    <button id="create-project-btn">Create</button>
                </div>
                <div class="project-info" id="project-info" hidden>
                    <p><strong>Media:</strong> <span id="media-count">0</span> files</p>
                    <p><strong>Status:</strong> <span id="project-status">Ready</span></p>
                </div>
            </div>
            <div class="upload-section">
                <h3>Upload Media</h3>
                <div id="drop-zone">
                    <p>Drag & drop files here</p>
                    <p class="small">or click to browse</p>
                    <input type="file" id="file-input" multiple hidden>
                </div>
                <div id="upload-progress" hidden></div>
            </div>
            <div class="status-section">
                <div class="status-dot" id="status-dot"></div>
                <span id="status-text">Checking...</span>
            </div>
        </aside>
        <main id="main">
            <div id="chat-messages">
                <div class="message system">
                    <div class="msg-content">
                        <p>Welcome to Blendy! Create a project and tell me what you want to edit.</p>
                        <p class="examples">Try: <em>"Add a video clip and fade in the audio"</em></p>
                    </div>
                </div>
            </div>
            <div id="input-area">
                <textarea id="chat-input" rows="2" placeholder="Describe your edit..."></textarea>
                <button id="send-btn">Send</button>
            </div>
        </main>
    </div>
    <script src="/app.js"></script>
</body>
</html>
```

- [ ] **Step 2: Write style.css**

```css
* { margin: 0; padding: 0; box-sizing: border-box; }

:root {
    --bg: #1a1a2e;
    --sidebar-bg: #16213e;
    --surface: #0f3460;
    --accent: #e94560;
    --text: #eee;
    --text-muted: #999;
    --border: #2a2a4a;
}

body {
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    background: var(--bg);
    color: var(--text);
    height: 100vh;
    display: flex;
}

#app {
    display: flex;
    width: 100%;
    height: 100vh;
}

/* Sidebar */
#sidebar {
    width: 280px;
    background: var(--sidebar-bg);
    border-right: 1px solid var(--border);
    padding: 20px;
    display: flex;
    flex-direction: column;
    gap: 20px;
    overflow-y: auto;
}

.sidebar-header h1 { font-size: 24px; color: var(--accent); }
.subtitle { color: var(--text-muted); font-size: 13px; }

h3 { font-size: 14px; text-transform: uppercase; letter-spacing: 1px; color: var(--text-muted); margin-bottom: 8px; }

#project-select {
    width: 100%;
    padding: 8px;
    background: var(--surface);
    color: var(--text);
    border: 1px solid var(--border);
    border-radius: 6px;
    margin-bottom: 8px;
}

.project-actions { display: flex; gap: 6px; }
#new-project-name { flex: 1; padding: 8px; background: var(--surface); color: var(--text); border: 1px solid var(--border); border-radius: 6px; }
#create-project-btn { padding: 8px 12px; background: var(--accent); color: white; border: none; border-radius: 6px; cursor: pointer; }

.project-info { font-size: 13px; margin-top: 8px; line-height: 1.6; }

#drop-zone {
    border: 2px dashed var(--border);
    border-radius: 8px;
    padding: 20px;
    text-align: center;
    cursor: pointer;
    transition: border-color 0.2s;
}
#drop-zone:hover { border-color: var(--accent); }
#drop-zone .small { font-size: 12px; color: var(--text-muted); }

.status-section { display: flex; align-items: center; gap: 8px; margin-top: auto; font-size: 13px; }
.status-dot { width: 8px; height: 8px; border-radius: 50%; background: #666; }
.status-dot.online { background: #4caf50; }
.status-dot.offline { background: var(--accent); }

/* Main */
#main { flex: 1; display: flex; flex-direction: column; }
#chat-messages { flex: 1; overflow-y: auto; padding: 20px; display: flex; flex-direction: column; gap: 12px; }

.message { max-width: 80%; padding: 12px 16px; border-radius: 12px; line-height: 1.5; }
.message.user { background: var(--surface); align-self: flex-end; }
.message.assistant { background: #1e3a5f; align-self: flex-start; }
.message.system { background: transparent; align-self: center; text-align: center; color: var(--text-muted); font-size: 14px; }
.message.system .examples { margin-top: 8px; font-style: italic; }

.msg-content p { margin-bottom: 4px; }
.msg-content p:last-child { margin-bottom: 0; }
.msg-tool-calls { font-size: 12px; color: var(--text-muted); margin-top: 4px; font-family: monospace; }

#input-area {
    display: flex;
    gap: 10px;
    padding: 16px 20px;
    border-top: 1px solid var(--border);
    background: var(--sidebar-bg);
}
#chat-input {
    flex: 1;
    padding: 10px;
    background: var(--surface);
    color: var(--text);
    border: 1px solid var(--border);
    border-radius: 8px;
    resize: none;
    font-family: inherit;
    font-size: 14px;
}
#chat-input:focus { outline: none; border-color: var(--accent); }
#send-btn {
    padding: 10px 20px;
    background: var(--accent);
    color: white;
    border: none;
    border-radius: 8px;
    cursor: pointer;
    font-weight: 600;
}
#send-btn:disabled { opacity: 0.5; cursor: not-allowed; }
```

- [ ] **Step 3: Write app.js**

```javascript
const API_BASE = '';

let currentProject = null;

// DOM refs
const chatMessages = document.getElementById('chat-messages');
const chatInput = document.getElementById('chat-input');
const sendBtn = document.getElementById('send-btn');
const projectSelect = document.getElementById('project-select');
const newProjectName = document.getElementById('new-project-name');
const createProjectBtn = document.getElementById('create-project-btn');
const dropZone = document.getElementById('drop-zone');
const fileInput = document.getElementById('file-input');
const statusDot = document.getElementById('status-dot');
const statusText = document.getElementById('status-text');
const projectInfo = document.getElementById('project-info');
const mediaCount = document.getElementById('media-count');
const uploadProgress = document.getElementById('upload-progress');

// Check health
async function checkHealth() {
    try {
        const res = await fetch(`${API_BASE}/health`);
        const data = await res.json();
        statusDot.className = 'status-dot online';
        statusText.textContent = data.ollama ? 'Ollama connected' : 'Ollama unavailable';
    } catch {
        statusDot.className = 'status-dot offline';
        statusText.textContent = 'Server offline';
    }
}

// Load projects
async function loadProjects() {
    try {
        const res = await fetch(`${API_BASE}/api/projects`);
        const data = await res.json();
        projectSelect.innerHTML = '<option value="">Select project...</option>';
        data.projects.forEach(p => {
            const opt = document.createElement('option');
            opt.value = p.name;
            opt.textContent = p.name + (p.has_blend ? ' ✅' : '');
            projectSelect.appendChild(opt);
        });
    } catch (e) {
        console.error('Failed to load projects', e);
    }
}

// Add message to chat
function addMessage(role, content, toolCalls) {
    const div = document.createElement('div');
    div.className = `message ${role}`;
    let html = `<div class="msg-content"><p>${content}</p></div>`;
    if (toolCalls && toolCalls.length > 0) {
        html += `<div class="msg-tool-calls">⚡ ${toolCalls.length} operation(s) executed</div>`;
    }
    div.innerHTML = html;
    chatMessages.appendChild(div);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

// Send chat message
async function sendMessage() {
    const message = chatInput.value.trim();
    if (!message) return;

    addMessage('user', message);
    chatInput.value = '';
    sendBtn.disabled = true;

    try {
        const res = await fetch(`${API_BASE}/api/chat`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                message,
                project: currentProject,
            }),
        });
        const data = await res.json();
        addMessage('assistant', data.response, data.tool_calls);

        if (data.current_project) {
            currentProject = data.current_project;
            projectSelect.value = currentProject;
            updateProjectInfo(currentProject);
        }
    } catch (e) {
        addMessage('system', '⚠️ Failed to reach Blendy server. Is it running?');
    } finally {
        sendBtn.disabled = false;
        chatInput.focus();
    }
}

// Create project
async function createProject() {
    const name = newProjectName.value.trim();
    if (!name) return;

    try {
        const res = await fetch(`${API_BASE}/api/projects`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name }),
        });
        if (res.ok) {
            newProjectName.value = '';
            await loadProjects();
            projectSelect.value = name;
            currentProject = name;
            updateProjectInfo(name);
            addMessage('system', `📁 Created project "${name}". Ready for editing!`);
        } else {
            const err = await res.json();
            addMessage('system', `⚠️ ${err.detail}`);
        }
    } catch (e) {
        addMessage('system', '⚠️ Failed to create project');
    }
}

// Update project info
async function updateProjectInfo(name) {
    try {
        const res = await fetch(`${API_BASE}/api/projects/${name}`);
        const data = await res.json();
        projectInfo.hidden = false;
        // Media count would need a separate endpoint or be tracked locally
        document.getElementById('project-status').textContent =
            data.blend_file ? 'Has .blend file' : 'New project';
    } catch {
        projectInfo.hidden = true;
    }
}

// Upload files
async function uploadFiles(files) {
    if (!currentProject) {
        addMessage('system', '⚠️ Select or create a project first');
        return;
    }
    uploadProgress.hidden = false;
    uploadProgress.textContent = `Uploading ${files.length} file(s)...`;

    for (const file of files) {
        const formData = new FormData();
        formData.append('file', file);

        try {
            const res = await fetch(`${API_BASE}/api/upload/${currentProject}`, {
                method: 'POST',
                body: formData,
            });
            if (res.ok) {
                addMessage('system', `📎 Uploaded "${file.name}" (${(file.size / 1024 / 1024).toFixed(1)} MB)`);
            }
        } catch (e) {
            addMessage('system', `⚠️ Failed to upload "${file.name}"`);
        }
    }

    uploadProgress.hidden = true;
}

// Event listeners
sendBtn.addEventListener('click', sendMessage);
chatInput.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        sendMessage();
    }
});

createProjectBtn.addEventListener('click', createProject);
newProjectName.addEventListener('keydown', (e) => {
    if (e.key === 'Enter') createProject();
});

projectSelect.addEventListener('change', () => {
    currentProject = projectSelect.value;
    if (currentProject) updateProjectInfo(currentProject);
});

dropZone.addEventListener('click', () => fileInput.click());
dropZone.addEventListener('dragover', (e) => { e.preventDefault(); dropZone.style.borderColor = '#e94560'; });
dropZone.addEventListener('dragleave', () => { dropZone.style.borderColor = ''; });
dropZone.addEventListener('drop', (e) => {
    e.preventDefault();
    dropZone.style.borderColor = '';
    uploadFiles(e.dataTransfer.files);
});
fileInput.addEventListener('change', () => {
    uploadFiles(fileInput.files);
    fileInput.value = '';
});

// Init
checkHealth();
loadProjects();
setInterval(checkHealth, 30000);
```

- [ ] **Step 4: Verify static files serve correctly**

Run server and check: `curl http://127.0.0.1:8000/` should return the HTML page.

- [ ] **Step 5: Commit**

```bash
git add app/agent/static/
git commit -m "feat: web chat UI for blendy agent"
```

---

### Task 8: Pinokio Start, Reset, Update Scripts

**Files:**
- Create: `start.js`
- Create: `reset.js`
- Create: `update.js`

**Interfaces:**
- Consumes: `app/agent/main.py` as the server to launch
- Produces: Pinokio lifecycle scripts

- [ ] **Step 1: Create start.js**

```javascript
module.exports = async (kernel) => {
  const availablePort = await kernel.port()
  return {
    daemon: true,
    run: [
      {
        method: "shell.run",
        params: {
          venv: "env",
          path: "app/agent",
          env: {
            BLENDY_PORT: availablePort,
          },
          message: [
            "python main.py",
          ],
          on: [{
            "event": "/http:\\/\\/\\S+/",
            "done": true
          }]
        }
      },
      {
        method: "local.set",
        params: {
          url: "http://127.0.0.1:" + availablePort
        }
      }
    ]
  }
}
```

- [ ] **Step 2: Create reset.js**

```javascript
module.exports = {
  run: [
    {
      method: "shell.run",
      params: {
        message: [
          "rm -rf app/env app/agent/__pycache__",
        ]
      }
    },
    {
      method: "notify",
      params: {
        html: "Blendy reset complete. Click 'Install' to reinstall."
      }
    }
  ]
}
```

- [ ] **Step 3: Create update.js**

```javascript
module.exports = {
  run: [
    {
      method: "shell.run",
      params: {
        message: "git pull"
      }
    },
    {
      method: "shell.run",
      params: {
        venv: "env",
        path: "app/agent",
        message: [
          "uv pip install -r requirements.txt"
        ]
      }
    },
    {
      method: "notify",
      params: {
        html: "Blendy updated to latest version!"
      }
    }
  ]
}
```

- [ ] **Step 4: Verify scripts load**

Check syntax: `node -e "require('./start.js')"` should show an async function (may need Pinokio context to fully resolve, but syntax check is sufficient).

- [ ] **Step 5: Commit**

```bash
git add start.js reset.js update.js
git commit -m "feat: pinokio start, reset, update scripts"
```

---

### Task 9: README & .gitignore

**Files:**
- Create: `README.md`
- Create: `.gitignore` (if not already present)

**Interfaces:**
- Consumes: All previous tasks
- Produces: Project documentation

- [ ] **Step 1: Write README.md**

Documentation covering:
- What Blendy is and does
- Prerequisites (Ollama with Qwen3.5 installed)
- Installation via Pinokio
- Usage: Creating projects, uploading media, chatting edits
- API documentation for programmatic access (chat, projects, upload endpoints)
- How it works (architecture diagram in ASCII)
- Troubleshooting

- [ ] **Step 2: Write .gitignore**

```
# OS
.DS_Store
Thumbs.db

# Python
__pycache__/
*.py[cod]
env/

# Pinokio
logs/

# User projects (created at runtime)
projects/

# Blender portable (downloaded by install)
app/blender/

# IDE
.vscode/
.idea/
```

- [ ] **Step 3: Commit**

```bash
git add README.md .gitignore
git commit -m "docs: readme and project documentation"
```

---

### Task 10: Pinokio.js Polish & Final Integration

**Files:**
- Modify: `pinokio.js`
- Modify: `install.js` (finalize with platform detection)

**Interfaces:**
- Consumes: All previous tasks
- Produces: Fully functional Pinokio launcher

- [ ] **Step 1: Write final pinokio.js**

Full dynamic menu with install dependency detection for Ollama:

```javascript
const path = require('path')
module.exports = {
  version: "7.0",
  title: "Blendy",
  description: "AI-powered Blender VSE editing agent — edit video with natural language, powered by Ollama",
  icon: "icon.png",
  menu: async (kernel, info) => {
    let installing = info.running("install.js")
    let installed = info.exists("app/blender/blender")
    let running = info.running("start.js")
    let ollamaInstalled = info.exists("/usr/local/bin/ollama") || info.exists("/usr/bin/ollama")

    if (installing) {
      return [{
        default: true,
        icon: "fa-solid fa-plug",
        text: "Installing",
        href: "install.js",
      }]
    } else if (installed) {
      if (!ollamaInstalled) {
        return [{
          icon: "fa-solid fa-triangle-exclamation",
          text: "Ollama not found — install it first",
          href: "https://ollama.com/download"
        }, {
          icon: "fa-solid fa-power-off",
          text: "Start",
          href: "start.js",
        }, {
          icon: "fa-solid fa-plug",
          text: "Update",
          href: "update.js",
        }, {
          icon: "fa-regular fa-circle-xmark",
          text: "Reset",
          href: "reset.js",
        }]
      }
      if (running) {
        let local = info.local("start.js")
        if (local && local.url) {
          return [{
            default: true,
            icon: "fa-solid fa-rocket",
            text: "Open Web UI",
            href: local.url,
          }, {
            icon: 'fa-solid fa-terminal',
            text: "Terminal",
            href: "start.js",
          }]
        } else {
          return [{
            default: true,
            icon: 'fa-solid fa-terminal',
            text: "Terminal",
            href: "start.js",
          }]
        }
      } else {
        return [{
          default: true,
          icon: "fa-solid fa-power-off",
          text: "Start",
          href: "start.js",
        }, {
          icon: "fa-solid fa-plug",
          text: "Update",
          href: "update.js",
        }, {
          icon: "fa-solid fa-plug",
          text: "Install",
          href: "install.js",
        }, {
          icon: "fa-regular fa-circle-xmark",
          text: "Reset",
          href: "reset.js",
        }]
      }
    } else {
      return [{
        default: true,
        icon: "fa-solid fa-plug",
        text: "Install",
        href: "install.js",
      }]
    }
  }
}
```

- [ ] **Step 2: Finalize install.js with platform-aware Blender download**

Update install.js to use `{{platform}}` for cross-platform Blender download.

- [ ] **Step 3: Verify all scripts are consistent**

Check that pinokio.js menu items reference correct file paths for install.js, start.js, reset.js, update.js.

- [ ] **Step 4: Final commit**

```bash
git add pinokio.js install.js
git commit -m "feat: final pinokio integration with platform detection"
```
