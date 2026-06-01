from django.db import models
from apps.common.models import TimeStampedModel
class Notification(TimeStampedModel):
    recipient_user_id = models.IntegerField(null=True, blank=True, db_index=True)
    recipient_employee_id = models.IntegerField(null=True, blank=True, db_index=True)
    type = models.CharField(max_length=80, db_index=True)
    title = models.CharField(max_length=180)
    message = models.TextField()
    status = models.CharField(max_length=20, default='new', db_index=True)
    sent_to_telegram = models.BooleanField(default=False)
    read_at = models.DateTimeField(null=True, blank=True)
