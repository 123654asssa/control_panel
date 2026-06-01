from django.conf import settings
from django.contrib.auth import logout
from django.shortcuts import redirect
from django.urls import reverse
from django.utils import timezone

from .services import create_security_event


class SessionSecurityMiddleware:
    """Web sessiya nazorati: idle timeout va activity timestamp.

    IP restriction ishlatilmaydi; sessiya uzoq ochiq qolib ketmasligi uchun vaqt nazorati qilinadi.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if getattr(request, 'user', None) and request.user.is_authenticated:
            path = request.path or ''
            if not path.startswith('/static/') and not path.startswith('/media/'):
                now_ts = int(timezone.now().timestamp())
                last_ts = request.session.get('security_last_activity_ts')
                timeout_minutes = int(getattr(settings, 'SECURITY_IDLE_TIMEOUT_MINUTES', 120))
                timeout_seconds = timeout_minutes * 60
                if last_ts and (now_ts - int(last_ts)) > timeout_seconds:
                    user = request.user
                    create_security_event(
                        event_type='session_idle_timeout',
                        title=f'Sessiya muddati tugadi: {user.username}',
                        severity='warning',
                        source='web',
                        request=request,
                        user=user,
                        metadata={'timeout_minutes': timeout_minutes},
                    )
                    logout(request)
                    return redirect(f"{settings.LOGIN_URL}?timeout=1")
                request.session['security_last_activity_ts'] = now_ts
        response = self.get_response(request)
        response.headers.setdefault('X-Content-Type-Options', 'nosniff')
        response.headers.setdefault('Referrer-Policy', 'same-origin')
        response.headers.setdefault('Permissions-Policy', 'camera=(), microphone=(), geolocation=()')
        return response
