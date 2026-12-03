import time
import logging
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

logging.basicConfig(level=logging.INFO)

class LoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        start_time = time.time()
        # Skip logging for health checks / root URL to reduce noise
        if request.url.path == "/":
            return await call_next(request)

        response = await call_next(request)
        process_time = time.time() - start_time
        logging.info(f"{request.method} {request.url} - {response.status_code} ({process_time:.2f}s)")
        return response