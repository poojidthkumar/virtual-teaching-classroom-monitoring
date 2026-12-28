"""The screens and the API fit together (M2-P08): every request in the page scripts has an endpoint,
and every page, script, style and picture that is named exists (M2-P09)."""
import re
from pathlib import Path

import pytest

from app.main import app

ROOT = Path(__file__).resolve().parents[2]
UI = [ROOT / "poojidth/m2-dashboard-apis/frontend-structure", ROOT / "nandha-kumar/m2-dashboards-ui",
      ROOT / "karthikeyan/m2-student-frontend", ROOT / "girishnath/m2-monitoring-reports-ui"]
FILES = sorted(f for folder in UI for f in folder.rglob("*") if f.suffix in (".js", ".html", ".css") and "vendor" not in f.parts)
CALL = re.compile(r"\bapi\.(get|post|put|patch|del|upload)\(\s*([\"'`])(/api/.*?)\2", re.DOTALL)
METHODS = {"get": "GET", "post": "POST", "put": "PUT", "patch": "PATCH", "del": "DELETE", "upload": "POST"}
ANY = "\0"          # a value that is only known in the browser


def endpoints() -> set[tuple[str, str]]:
    return {(method.upper(), path) for path, item in app.openapi()["paths"].items() for method in item}


def calls() -> list[tuple[str, str, str]]:
    found = []
    for file in FILES:
        text = file.read_text(encoding="utf-8")
        for kind, _, path in CALL.findall(text):
            path = re.sub(r"\$\{(?:[^{}]|\{[^{}]*\})*\}", ANY, path).split("?")[0]
            found.append((METHODS[kind], path, file.relative_to(ROOT).as_posix()))
    return found


def fits(called: str, path: str) -> bool:
    pattern = "".join(".+" if part == ANY else re.escape(part) for part in re.split(f"({ANY})", called))
    template = "[^/]+".join(re.escape(part) for part in re.split(r"\{[^}]+\}", path))
    return bool(re.fullmatch(pattern, re.sub(r"\{[^}]+\}", "1", path)) or re.fullmatch(template, called.replace(ANY, "1")))


def test_every_request_of_the_screens_has_an_endpoint():
    known, made = endpoints(), calls()
    assert len(made) > 60                    # the search itself still works
    missing = [f"{method} {path.replace(ANY, '{..}')}  ({file})" for method, path, file in made
               if not any(method == m and fits(path, p) for m, p in known)]
    assert missing == []


LINK = re.compile(r"""(?:href|src)=["']([^"'$<>{}]+)["']|from\s+["']([^"']+\.js)["']|import\(["']([^"']+)["']\)|url\(["']?([^"')$]+)["']?\)""")


def test_every_named_file_and_page_exists(client):
    broken = []
    for file in FILES:
        base = "http://testserver" + _address(file)
        for groups in LINK.findall(file.read_text(encoding="utf-8")):
            link = next(g for g in groups if g)
            if groups[3] and file.suffix == ".js":
                continue                    # a function called url(), not a style
            if link.startswith(("http", "data:", "#", "mailto:", "blob:")):
                continue
            url = str(client.base_url.join(base).join(link)).split("#")[0]
            if client.get(url, follow_redirects=True).status_code != 200:
                broken.append(f"{link}  ({file.relative_to(ROOT).as_posix()})")
    assert broken == []


def _address(file: Path) -> str:
    places = {"poojidth/m2-dashboard-apis/frontend-structure": "/ui/core", "nandha-kumar/m2-dashboards-ui/wireframes-and-design-system": "/ui/design",
              "nandha-kumar/m2-dashboards-ui": "/ui/dashboards", "karthikeyan/m2-student-frontend": "/ui/student",
              "girishnath/m2-monitoring-reports-ui": "/ui/monitoring"}
    name = file.relative_to(ROOT).as_posix()
    folder = next(f for f in places if name.startswith(f + "/"))
    return places[folder] + name[len(folder):]


@pytest.mark.parametrize("name", ["routes.js"])
def test_every_screen_of_the_menu_opens(client, name):
    text = (UI[0] / "js" / name).read_text(encoding="utf-8")
    paths = re.findall(r'path: "(/ui/[^"]+)"', text)
    assert len(paths) >= 14
    assert [p for p in paths if client.get(p).status_code != 200] == []
