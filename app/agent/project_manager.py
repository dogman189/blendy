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
