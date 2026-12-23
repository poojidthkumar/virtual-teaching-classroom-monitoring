"""Serve the Module 2 web UI from the team members' folders (M2-P01).

Each member keeps their screens in their own repository folder. The backend
mounts those folders under /ui/..., so the UI and the API share one origin.
"""
import mimetypes
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

REPO_ROOT = Path(__file__).resolve().parents[2]

# URL prefix -> folder (relative to the repository root)
UI_MOUNTS = {
    "/ui/core": "poojidth/m2-dashboard-apis/frontend-structure",
    "/ui/design": "nandha-kumar/m2-dashboards-ui/wireframes-and-design-system",
    "/ui/dashboards": "nandha-kumar/m2-dashboards-ui",
    "/ui/student": "karthikeyan/m2-student-frontend",
    "/ui/monitoring": "girishnath/m2-monitoring-reports-ui",
}

HOME_PAGE = "/ui/student/home-ui/"

# Some Windows installations map .js to text/plain in the registry, which makes
# browsers refuse ES modules. Register the correct types explicitly.
mimetypes.add_type("text/javascript", ".js")
mimetypes.add_type("text/css", ".css")
mimetypes.add_type("image/svg+xml", ".svg")
mimetypes.add_type("font/woff2", ".woff2")


def mount_frontend(app: FastAPI) -> list[str]:
    """Mount every UI folder that exists and add the / -> home page redirect."""
    mounted = []
    for prefix, folder in UI_MOUNTS.items():
        directory = REPO_ROOT / folder
        if directory.is_dir():
            app.mount(prefix, StaticFiles(directory=directory, html=True), name=prefix.strip("/").replace("/", "-"))
            mounted.append(prefix)

    @app.get("/", include_in_schema=False)
    def root():
        return RedirectResponse(HOME_PAGE)

    return mounted
