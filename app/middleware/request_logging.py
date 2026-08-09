import time
import uuid

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.core.logging import get_logger, request_id_var

REQUEST_ID_HEADER = "x-request-id"

logger = get_logger("app.request")


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Logs one line at request start and one at completion, with monotonic timing."""

    async def dispatch(self, request: Request, call_next) -> Response:
        request_id = request.headers.get(REQUEST_ID_HEADER) or str(uuid.uuid4())
        request_id_token = request_id_var.set(request_id)
        started_at = time.perf_counter()

        logger.info(
            "request started",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
            },
        )

        try:
            response = await call_next(request)
        except Exception:
            logger.exception(
                "request failed",
                extra=self._completion_fields(request, request_id, 500, started_at),
            )
            raise
        finally:
            request_id_var.reset(request_id_token)

        fields = self._completion_fields(request, request_id, response.status_code, started_at)
        self._log_completion(response.status_code, fields)
        response.headers[REQUEST_ID_HEADER] = request_id
        return response

    @staticmethod
    def _completion_fields(
        request: Request, request_id: str, status_code: int, started_at: float
    ) -> dict[str, object]:
        return {
            "request_id": request_id,
            "method": request.method,
            "path": request.url.path,
            "status_code": status_code,
            "duration_ms": round((time.perf_counter() - started_at) * 1000, 2),
        }

    @staticmethod
    def _log_completion(status_code: int, fields: dict[str, object]) -> None:
        if status_code >= 500:
            logger.error("request completed", extra=fields)
        elif status_code >= 400:
            logger.warning("request completed", extra=fields)
        else:
            logger.info("request completed", extra=fields)
