from django.db import models
from apps.common.models import TimeStampedModel, StatusChoices
from apps.accounts.models import Role

class Employee(TimeStampedModel):
    full_name = models.CharField(max_length=180)
    phone = models.CharField(max_length=32, blank=True)
    position = models.CharField(max_length=120, blank=True)
    role = models.ForeignKey(Role, on_delete=models.PROTECT, null=True, blank=True)
    language = models.CharField(max_length=5, choices=[('uz','O‘zbekcha'),('ru','Русский')], default='uz')
    status = models.CharField(max_length=20, choices=StatusChoices.choices, default=StatusChoices.ACTIVE, db_index=True)
    can_use_bot = models.BooleanField(default=True)
    can_use_web = models.BooleanField(default=False)
    note = models.TextField(blank=True)
    def __str__(self): return self.full_name

class TelegramAccount(TimeStampedModel):
    employee = models.OneToOneField(Employee, on_delete=models.CASCADE, related_name='telegram')
    telegram_id = models.BigIntegerField(unique=True, db_index=True)
    username = models.CharField(max_length=120, blank=True)
    first_name = models.CharField(max_length=120, blank=True)
    last_name = models.CharField(max_length=120, blank=True)
    is_allowed = models.BooleanField(default=True)
    blocked_at = models.DateTimeField(null=True, blank=True)
    last_seen_at = models.DateTimeField(null=True, blank=True)
    def __str__(self): return f'{self.employee.full_name} ({self.telegram_id})'

class BotButtonPermission(TimeStampedModel):
    role = models.ForeignKey(Role, on_delete=models.CASCADE, related_name='bot_buttons')
    code = models.SlugField()
    title_uz = models.CharField(max_length=120)
    title_ru = models.CharField(max_length=120, blank=True)
    is_active = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=100)
    class Meta:
        unique_together = [('role','code')]
        ordering = ['sort_order','id']
    def __str__(self): return f'{self.role}: {self.title_uz}'
