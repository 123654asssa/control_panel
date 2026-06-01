from django.conf import settings

from .services import record_error, record_exception
from .models import ErrorEvent


class ErrorCaptureMiddleware:
    """Records web exceptions and 5xx responses without hiding the original error."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        try:
            response = self.get_response(request)
        except Exception as exc:
            record_exception(exc, request=request, source=ErrorEvent.SOURCE_WEB)
            raise

        try:
            if getattr(settings, 'MONITORING_CAPTURE_5XX_RESPONSES', True) and getattr(response, 'status_code', 200) >= 500:
                record_error(
                    title=f'HTTP {response.status_code}',
                    message=f'Web response returned HTTP {response.status_code}',
                    severity=ErrorEvent.SEVERITY_ERROR,
                    source=ErrorEvent.SOURCE_WEB,
                    path=getattr(request, 'path', ''),
                    method=getattr(request, 'method', ''),
                    user_id=getattr(getattr(request, 'user', None), 'id', None) if getattr(getattr(request, 'user', None), 'is_authenticated', False) else None,
                    ip_address=request.META.get('REMOTE_ADDR'),
                    user_agent=request.META.get('HTTP_USER_AGENT', ''),
                )
        except Exception:
            pass
        return response
