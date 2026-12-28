"""Module 2 frontend serving tests (M2-P01)."""
from app.frontend import HOME_PAGE


def test_root_opens_the_home_page(client):
    response = client.get("/", follow_redirects=False)
    assert response.status_code == 307
    assert response.headers["location"] == HOME_PAGE


def test_core_modules_are_served_as_javascript(client):
    for name in ("api.js", "auth.js", "routes.js", "layout.js"):
        response = client.get(f"/ui/core/js/{name}")
        assert response.status_code == 200, name
        assert "javascript" in response.headers["content-type"], name


def test_design_system_is_served(client):
    css = client.get("/ui/design/css/learnx.css")
    assert css.status_code == 200
    assert css.headers["content-type"].startswith("text/css")
    assert client.get("/ui/design/img/learnx-mark.svg").headers["content-type"].startswith("image/svg+xml")
    assert client.get("/ui/design/img/logo-badge.svg").headers["content-type"].startswith("image/svg+xml")


def test_missing_ui_file_returns_404(client):
    assert client.get("/ui/core/js/missing.js").status_code == 404


def test_api_routes_still_work(client):
    assert client.get("/health").json()["status"] == "ok"
