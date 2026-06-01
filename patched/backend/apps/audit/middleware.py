from .models import AuditLog

class AuditRequestMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
    def __call__(self, request):
        response = self.get_response(request)
        if request.user.is_authenticated and request.method in {'POST','PUT','PATCH','DELETE'}:
            try:
                AuditLog.objects.create(
                    user_id_snapshot=request.user.id,
                    action=f'web_{request.method.lower()}',
                    entity_type='http_request',
                    entity_id=request.path[:64],
                    ip_address=self._ip(request),
                    user_agent=request.META.get('HTTP_USER_AGENT','')[:1000],
                    source='web',
                )
            except Exception:
                pass
        return response
    def _ip(self, request):
        forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
        return forwarded.split(',')[0].strip() if forwarded else request.META.get('REMOTE_ADDR')
