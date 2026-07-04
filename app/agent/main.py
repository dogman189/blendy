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
