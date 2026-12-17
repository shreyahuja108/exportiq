"""Small single-process HTTP boundary. External ingress is still needed for shared use."""

import os
import time
from collections import OrderedDict
from uuid import uuid4

from starlette.datastructures import Headers, MutableHeaders
from starlette.responses import JSONResponse

from backend.database import log


class Guard:
    def __init__(self, app):
        self.app = app
        self.windows = OrderedDict()
        self.limit = int(os.getenv("REQUESTS_PER_MINUTE", "240"))
        self.max_body = 16384

    def admit(self, key, start):
        since, count = self.windows.pop(key, (start, 0))
        if start - since >= 60:
            since, count = start, 0
        self.windows[key] = (since, count + 1)
        if len(self.windows) > 4096:
            self.windows.popitem(last=False)
        return count < self.limit

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        start = time.monotonic()
        ident = uuid4().hex

        async def traced(message):
            if message["type"] == "http.response.start":
                ms = round(1000 * (time.monotonic() - start), 2)
                headers = MutableHeaders(scope=message)
                headers.update(
                    {
                        "X-Request-ID": ident,
                        "Server-Timing": f"app;dur={ms}",
                        "X-Content-Type-Options": "nosniff",
                        "X-Frame-Options": "DENY",
                        "Cache-Control": "no-store",
                        "Referrer-Policy": "no-referrer",
                    }
                )
                log(
                    "request",
                    request_id=ident,
                    method=scope["method"],
                    route=getattr(scope.get("route"), "path", "unknown"),
                    status=message["status"],
                    ms=ms,
                )
            await send(message)

        async def reject(status, detail):
            await JSONResponse({"detail": detail}, status)(scope, receive, traced)

        path = scope["path"]
        if os.getenv("PUBLIC_DEMO", "false").lower() == "true" and (
            scope["method"] != "GET"
            or not path.startswith("/api/")
            or path.rstrip("/") in {"/api/pipeline", "/api/vintages", "/api/revisions"}
        ):
            return await reject(404, "Unavailable")
        if not self.admit((scope.get("client") or ("local",))[0], start):
            return await reject(429, "Request limit reached. Retry in one minute.")
        headers = Headers(scope=scope)
        if (
            scope["method"] == "POST"
            and headers.get("content-type", "").split(";")[0].strip().lower() != "application/json"
        ):
            return await reject(415, "JSON required")
        size = headers.get("content-length", "0")
        if not size.isdecimal() or len(size) > 8 or int(size) > self.max_body:
            return await reject(413, "Request too large")
        body = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            body.extend(message.get("body", b""))
            if len(body) > self.max_body:
                return await reject(413, "Request too large")
            if not message.get("more_body"):
                break
        sent = False

        async def replay():
            nonlocal sent
            if sent:
                return await receive()
            sent = True
            return {"type": "http.request", "body": bytes(body), "more_body": False}

        await self.app(scope, replay, traced)
