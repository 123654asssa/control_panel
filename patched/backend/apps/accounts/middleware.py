from __future__ import annotations

from django.core.exceptions import PermissionDenied
from django.urls import resolve, Resolver404

from .permissions import ACTION_PATH_PERMISSION_MAP, PATH_PERMISSION_MAP, user_has_permission


class PermissionRequiredByPathMiddleware:
    """Coarse module-level access control for the custom web panel.

    This protects modules even if a developer forgets to add a decorator to a
    new view. Django admin, auth routes, static/media and 2FA verification are
    intentionally excluded.
    """

    EXEMPT_PREFIXES = (
        '/admin/', '/login/', '/logout/', '/static/', '/media/', '/favicon.ico', '/security/2fa/'
    )

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if getattr(request, 'user', None) and request.user.is_authenticated:
            required = self._permission_for_request(request)
            if required and not user_has_permission(request.user, required):
                raise PermissionDenied('Bu modul uchun sizda ruxsat yo‘q.')
        return self.get_response(request)

    def _permission_for_request(self, request):
        path = request.path or '/'
        if any(path.startswith(prefix) for prefix in self.EXEMPT_PREFIXES):
            return None

        # Root dashboard only.
        if path == '/':
            return PATH_PERMISSION_MAP['/']

        # Destructive/write actions can require stricter permissions.
        if request.method == 'POST':
            for prefix in sorted(ACTION_PATH_PERMISSION_MAP, key=len, reverse=True):
                if path.startswith(prefix):
                    return ACTION_PATH_PERMISSION_MAP[prefix]
            if '/approve/' in path or '/reject/' in path or path.endswith('/approve/') or path.endswith('/reject/'):
                return 'approve_operations'
            if '/delete' in path or path.endswith('/delete-file/'):
                return 'manage_backups' if path.startswith('/backups/') else 'manage_documents'

        for prefix in sorted(PATH_PERMISSION_MAP, key=len, reverse=True):
            if prefix != '/' and path.startswith(prefix):
                return PATH_PERMISSION_MAP[prefix]
        return None
