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
