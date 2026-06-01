from __future__ import annotations

from django.db.models import QuerySet

from .models import Attachment


def attachments_for(entity_type: str, entity_id: int) -> QuerySet:
    return Attachment.objects.filter(entity_type=entity_type, entity_id=entity_id, is_deleted=False)


def has_required_attachment(entity_type: str, entity_id: int) -> bool:
    return attachments_for(entity_type, entity_id).exists()


def create_attachment(*, entity_type: str, entity_id: int, uploaded_file, document_type='other', note='', user=None, employee=None, source='web', required=False) -> Attachment:
    att = Attachment(
        entity_type=entity_type,
        entity_id=entity_id,
        document_type=document_type or 'other',
        file=uploaded_file,
        note=note or '',
        uploaded_by=user if getattr(user, 'is_authenticated', False) else None,
        uploaded_by_employee=employee,
        source=source,
        is_required_for_high_value=required,
    )
    att.full_clean()
    att.save()
    return att
