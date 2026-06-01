from django.apps import apps
from django.db.models.signals import post_save

from .services import sync_approval, ENTITY_CONFIG


def _receiver(entity_type):
    def inner(sender, instance, created, **kwargs):
        try:
            sync_approval(entity_type, instance)
        except Exception:
            # Approval signal hech qachon asosiy operatsiyani yiqitmasin.
            pass
    return inner

for entity_type, cfg in ENTITY_CONFIG.items():
    try:
        app_label, model_name = cfg['model'].split('.')
        model = apps.get_model(app_label, model_name)
        post_save.connect(_receiver(entity_type), sender=model, dispatch_uid=f'phase7_approval_{entity_type}')
    except Exception:
        continue
