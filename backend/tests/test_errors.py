"""Error format, request id and CORS tests (M1-P07)."""
FRONTEND = "http://localhost:5500"


def test_every_response_has_request_id(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.headers.get("x-request-id")


def test_error_body_has_detail_and_request_id(client):
    response = client.get("/does-not-exist")
    assert response.status_code == 404
    body = response.json()
    assert body["detail"] == "Not Found"
    assert body["request_id"] == response.headers["x-request-id"]


def test_validation_errors_use_the_same_format(client):
    response = client.post("/api/auth/register", json={"name": "x"})
    assert response.status_code == 422
    body = response.json()
    assert set(body) == {"detail", "request_id"}
    assert all({"loc", "msg", "type"} <= set(err) for err in body["detail"])


def test_unexpected_error_hides_internal_details(client):
    response = client.get("/debug/error")
    assert response.status_code == 500
    assert response.json()["detail"] == "Internal server error"
    assert "Traceback" not in response.text and "RuntimeError" not in response.text


def test_cors_allows_configured_frontend(client):
    response = client.options(
        "/api/teacher/courses",
        headers={"Origin": FRONTEND, "Access-Control-Request-Method": "POST"},
    )
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == FRONTEND


def test_cors_blocks_unknown_origin(client):
    response = client.options(
        "/api/teacher/courses",
        headers={"Origin": "http://unknown-site.example", "Access-Control-Request-Method": "POST"},
    )
    assert "access-control-allow-origin" not in response.headers
