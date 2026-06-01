from django.db import models
from apps.common.models import TimeStampedModel, StatusChoices
from apps.employees.models import Employee

class Warehouse(TimeStampedModel):
    TYPE_CHOICES = [
        ('raw_material', 'Xomashyo ombori'),
        ('production', 'Ishlab chiqarish oldi'),
        ('finished_goods', 'Tayyor mahsulot ombori'),
        ('temporary', 'Vaqtinchalik joy / mashina usti'),
        ('waste', 'Chiqindi ombori'),
    ]
    name = models.CharField(max_length=160, unique=True)
    type = models.CharField(max_length=32, choices=TYPE_CHOICES, default='raw_material', db_index=True)
    location = models.CharField(max_length=220, blank=True)
    responsible_employee = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True, blank=True, related_name='warehouses')
    status = models.CharField(max_length=20, choices=StatusChoices.choices, default=StatusChoices.ACTIVE, db_index=True)
    note = models.TextField(blank=True)

    class Meta:
        ordering = ['name']
        indexes = [models.Index(fields=['type','status'])]

    def __str__(self):
        return self.name
