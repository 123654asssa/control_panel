from __future__ import annotations

from django.contrib.auth.models import User
from django.db import models
from apps.common.models import TimeStampedModel


class QualityStatus(models.TextChoices):
    PENDING = 'pending', 'Kutilmoqda'
    APPROVED = 'approved', 'Tasdiqlandi'
    MERGED = 'merged', 'Birlashtirildi'
    IGNORED = 'ignored', 'E’tiborsiz qoldirildi'
    REJECTED = 'rejected', 'Rad etildi'
    OPEN = 'open', 'Ochiq'
    CLOSED = 'closed', 'Yopildi'


class Severity(models.TextChoices):
    INFO = 'info', 'Info'
    WARNING = 'warning', 'Ogohlantirish'
    HIGH = 'high', 'Yuqori'
    CRITICAL = 'critical', 'Kritik'


class DataQualityRule(TimeStampedModel):
    RULE_CHOICES = [
        ('product_duplicate', 'Mahsulot dubl tekshiruvi'),
        ('partner_duplicate', 'Hamkor dubl tekshiruvi'),
        ('price_range', 'Narx chegarasi'),
        ('quantity_range', 'Miqdor chegarasi'),
        ('required_document', 'Hujjat majburiyligi'),
    ]
    name = models.CharField(max_length=180)
    rule_type = models.CharField(max_length=40, choices=RULE_CHOICES, db_index=True)
    is_active = models.BooleanField(default=True, db_index=True)
    severity = models.CharField(max_length=16, choices=Severity.choices, default=Severity.WARNING)
    min_value = models.DecimalField(max_digits=18, decimal_places=3, null=True, blank=True)
    max_value = models.DecimalField(max_digits=18, decimal_places=3, null=True, blank=True)
    threshold = models.DecimalField(max_digits=5, decimal_places=2, default=0.82)
    message_uz = models.TextField(blank=True)
    message_ru = models.TextField(blank=True)

    class Meta:
        ordering = ['rule_type', 'name']
        indexes = [models.Index(fields=['rule_type', 'is_active'])]

    def __str__(self):
        return self.name


class DuplicateCandidate(TimeStampedModel):
    ENTITY_CHOICES = [('product', 'Mahsulot'), ('partner', 'Hamkor')]
    entity_type = models.CharField(max_length=20, choices=ENTITY_CHOICES, db_index=True)
    candidate_name = models.CharField(max_length=220)
    normalized_name = models.CharField(max_length=240, db_index=True)
    existing_name = models.CharField(max_length=220, blank=True)
    existing_model = models.CharField(max_length=60, blank=True)
    existing_id = models.PositiveBigIntegerField(null=True, blank=True)
    similarity_score = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    reason = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=QualityStatus.choices, default=QualityStatus.PENDING, db_index=True)
    resolved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='resolved_duplicate_candidates')
    resolved_at = models.DateTimeField(null=True, blank=True)
    resolution_note = models.TextField(blank=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['entity_type', 'status']),
            models.Index(fields=['normalized_name']),
            models.Index(fields=['similarity_score']),
        ]
        unique_together = [('entity_type', 'normalized_name', 'existing_model', 'existing_id')]

    def __str__(self):
        return f'{self.candidate_name} → {self.existing_name or "?"}'


class ValidationWarning(TimeStampedModel):
    entity_type = models.CharField(max_length=80, db_index=True)
    entity_id = models.PositiveBigIntegerField(null=True, blank=True, db_index=True)
    code = models.CharField(max_length=80, db_index=True)
    severity = models.CharField(max_length=16, choices=Severity.choices, default=Severity.WARNING, db_index=True)
    title = models.CharField(max_length=220)
    message = models.TextField()
    old_value = models.CharField(max_length=200, blank=True)
    new_value = models.CharField(max_length=200, blank=True)
    status = models.CharField(max_length=20, choices=QualityStatus.choices, default=QualityStatus.OPEN, db_index=True)
    source = models.CharField(max_length=30, default='system', db_index=True)
    created_by_user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='data_quality_warnings')
    resolved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='resolved_data_quality_warnings')
    resolved_at = models.DateTimeField(null=True, blank=True)
    resolution_note = models.TextField(blank=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['entity_type', 'entity_id']),
            models.Index(fields=['status', 'severity']),
            models.Index(fields=['code', 'status']),
        ]

    def __str__(self):
        return f'{self.severity}: {self.title}'


class AliasMergeLog(TimeStampedModel):
    TARGET_CHOICES = [('product', 'Mahsulot'), ('partner', 'Hamkor')]
    target_type = models.CharField(max_length=20, choices=TARGET_CHOICES, db_index=True)
    target_id = models.PositiveBigIntegerField(db_index=True)
    target_name = models.CharField(max_length=220)
    alias = models.CharField(max_length=220)
    normalized_alias = models.CharField(max_length=240, db_index=True)
    action = models.CharField(max_length=40, default='alias_linked', db_index=True)
    note = models.TextField(blank=True)
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='alias_merge_logs')

    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['target_type', 'target_id']), models.Index(fields=['normalized_alias'])]

    def __str__(self):
        return f'{self.alias} → {self.target_name}'
