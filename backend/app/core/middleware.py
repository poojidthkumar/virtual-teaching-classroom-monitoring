"""Request logging and last-resort error handling (M1-P07)."""
import logging
import time
import uuid

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

logger = logging.getLogger("app.request")

REQUEST_ID_HEADER = "X-Request-ID"


def register_request_middleware(app: FastAPI) -> None:
    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        # Reuse a client-supplied id when it is short and safe, otherwise create one.
        incoming = request.headers.get(REQUEST_ID_HEADER, "")
        request_id = incoming if incoming.isalnum() and len(incoming) <= 64 else uuid.uuid4().hex[:12]
        request.state.request_id = request_id
        start = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception:
            # Unhandled error: log the full stack trace, but never send it to the client.
            elapsed = (time.perf_counter() - start) * 1000
            logger.exception(
                "%s %s -> 500 (%.1f ms) [%s] unhandled error",
                request.method, request.url.path, elapsed, request_id,
            )
            response = JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content={"detail": "Internal server error", "request_id": request_id},
            )
        else:
            elapsed = (time.perf_counter() - start) * 1000
            level = logging.WARNING if response.status_code >= 400 else logging.INFO
            logger.log(
                level, "%s %s -> %s (%.1f ms) [%s]",
                request.method, request.url.path, response.status_code, elapsed, request_id,
            )
        response.headers[REQUEST_ID_HEADER] = request_id
        return response
