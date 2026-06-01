from django.apps import AppConfig

class ApprovalsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.approvals'
    verbose_name = 'Tasdiqlashlar markazi'

    def ready(self):
        try:
            from . import signals  # noqa
        except Exception:
            # App registry tayyor bo‘lmagan / oldingi phase to‘liq o‘rnatilmagan holatda service yiqilmasin.
            pass
