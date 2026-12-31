"""Browser protection headers for the web UI and the API."""
from fastapi import FastAPI, Request

# Every script, font and picture comes from this server. Voices are blob: URLs,
# icons are data: URLs, and a few elements have a style attribute.
CONTENT_POLICY = "; ".join([
    "default-src 'self'",
    "script-src 'self'",
    "style-src 'self' 'unsafe-inline'",
    "img-src 'self' data: blob:",
    "media-src 'self' blob:",
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "frame-ancestors 'none'",
])
HEADERS = {
    "Content-Security-Policy": CONTENT_POLICY,
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "same-origin",
    "Permissions-Policy": "camera=(self), microphone=(self), geolocation=(), payment=()",
}
API_DOCS = ("/docs", "/redoc")        # development only; they load scripts from a CDN


def register_security_headers(app: FastAPI, https: bool) -> None:
    @app.middleware("http")
    async def add_headers(request: Request, call_next):
        response = await call_next(request)
        if not request.url.path.startswith(API_DOCS):
            response.headers.update(HEADERS)
        if https:
            response.headers["Strict-Transport-Security"] = "max-age=31536000"
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        elif request.url.path.endswith((".woff2", ".ttf")) and response.status_code in (200, 304):
            response.headers["Cache-Control"] = "max-age=604800"     # fonts never change; asking again delays the text
        else:
            # The browser asks each time if a file changed (a short 304 answer when not). Without this it
            # mixes old and new scripts after an update, and the 3D teacher does not start.
            response.headers.setdefault("Cache-Control", "no-cache")
        return response
