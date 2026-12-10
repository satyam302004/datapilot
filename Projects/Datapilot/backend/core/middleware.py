"""
Security middleware — request-size guard.
"""

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse


class MaxBodySizeMiddleware(BaseHTTPMiddleware):
    """Rejects a request whose declared Content-Length exceeds max_bytes,
    before its body is read. Defense-in-depth alongside the per-endpoint
    checks (e.g. dataset upload's own chunked size cap, which still
    applies even if Content-Length is absent or wrong) — this just
    fails fast on any endpoint for an obviously oversized body.
    """

    def __init__(self, app, max_bytes: int):
        super().__init__(app)
        self.max_bytes = max_bytes

    async def dispatch(self, request, call_next):
        content_length = request.headers.get("content-length")
        if content_length is not None:
            try:
                too_large = int(content_length) > self.max_bytes
            except ValueError:
                too_large = False
            if too_large:
                return JSONResponse(status_code=413, content={"detail": "Request body too large."})
        return await call_next(request)
