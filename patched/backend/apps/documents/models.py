from __future__ import annotations

import os
import uuid
from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from apps.common.models import TimeStampedModel
from apps.employees.models import Employee

ALLOWED_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp', '.pdf', '.docx', '.xlsx'}
ALLOWED_CONTENT_TYPES = {
    'image/jpeg', 'image/png', 'image/webp', 'application/pdf',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
}
MAX_UPLOAD_SIZE = getattr(settings, 'MAX_ATTACHMENT_UPLOAD_SIZE', 15 * 1024 * 1024)  # default 15 MB

ENTITY_CHOICES = [
    ('stock_entry', 'Xomashyo kirim'),
    ('stock_output', 'Xomashyo chiqim'),
    ('sale', 'Savdo'),
    ('money_transaction', 'Pul operatsiyasi'),
    ('debt', 'Qarz'),
    ('debt_payment', 'Qarz to‘lovi'),
    ('correction_request', 'Tuzatish so‘rovi'),
]

DOCUMENT_TYPE_CHOICES = [
    ('invoice', 'Nakladnoy / schyot-faktura'),
    ('receipt', 'Chek / kvitansiya'),
    ('vehicle_photo', 'Yuk/mashina rasmi'),
    ('contract', 'Shartnoma'),
    ('quality_doc', 'Sifat hujjati'),
    ('other', 'Boshqa'),
]


def attachment_upload_to(instance: 'Attachment', filename: str) -> str:
    ext = Path(filename).suffix.lower()
    safe_name = f'{uuid.uuid4().hex}{ext}'
    today = timezone.localtime().strftime('%Y/%m/%d')
    return f'attachments/{instance.entity_type}/{today}/{safe_name}'


def validate_upload_file(uploaded_file):
    name = getattr(uploaded_file, 'name', '') or ''
    ext = Path(name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValidationError('Faqat JPG, PNG, WEBP, PDF, DOCX yoki XLSX fayl yuklash mumkin.')
    size = getattr(uploaded_file, 'size', 0) or 0
    if size > MAX_UPLOAD_SIZE:
        raise ValidationError(f'Fayl hajmi {round(MAX_UPLOAD_SIZE / 1024 / 1024)} MB dan oshmasligi kerak.')
    content_type = getattr(uploaded_file, 'content_type', '') or ''
    if content_type and content_type not in ALLOWED_CONTENT_TYPES:
        raise ValidationError('Fayl turi ruxsat etilmagan.')


class Attachment(TimeStampedModel):
    entity_type = models.CharField(max_length=80, choices=ENTITY_CHOICES, db_index=True)
    entity_id = models.PositiveBigIntegerField(db_index=True)
    document_type = models.CharField(max_length=40, choices=DOCUMENT_TYPE_CHOICES, default='other')
    file = models.FileField(upload_to=attachment_upload_to, validators=[validate_upload_file])
    original_name = models.CharField(max_length=255, blank=True)
    content_type = models.CharField(max_length=120, blank=True)
    file_size = models.PositiveBigIntegerField(default=0)
    note = models.TextField(blank=True)
    source = models.CharField(max_length=20, choices=[('web','Web'),('telegram_bot','Telegram bot')], default='web')
    uploaded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='uploaded_attachments')
    uploaded_by_employee = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True, blank=True, related_name='uploaded_attachments')
    is_required_for_high_value = models.BooleanField(default=False, db_index=True)
    is_deleted = models.BooleanField(default=False, db_index=True)
    deleted_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='deleted_attachments')
    deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['entity_type','entity_id','is_deleted']),
            models.Index(fields=['is_required_for_high_value','is_deleted']),
            models.Index(fields=['created_at','document_type']),
        ]

    def save(self, *args, **kwargs):
        if self.file:
            self.original_name = self.original_name or os.path.basename(getattr(self.file, 'name', '') or '')[:255]
            self.file_size = self.file_size or getattr(self.file, 'size', 0) or 0
            self.content_type = self.content_type or getattr(self.file, 'content_type', '') or ''
        super().save(*args, **kwargs)

    @property
    def filename(self):
        return self.original_name or os.path.basename(self.file.name)

    @property
    def size_mb(self):
        return round((self.file_size or 0) / 1024 / 1024, 2)

    def soft_delete(self, user=None):
        self.is_deleted = True
        self.deleted_by = user
        self.deleted_at = timezone.now()
        self.save(update_fields=['is_deleted','deleted_by','deleted_at','updated_at'])

    def __str__(self):
        return f'{self.get_entity_type_display()} #{self.entity_id}: {self.filename}'
