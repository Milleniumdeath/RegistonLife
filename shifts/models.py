import uuid
from django.db import models
from django.conf import settings


class ShiftType(models.TextChoices):
    SHIFT_1 = 'shift_1', '1-smena (09:00 - 19:00)'
    SHIFT_2 = 'shift_2', '2-smena (19:00 - 09:00)'


class Shift(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    worker = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    shift_type = models.CharField(max_length=10, choices=ShiftType.choices)
    started_at = models.DateTimeField(auto_now_add=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    total_income = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_expense = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    net_profit = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_visitors = models.PositiveIntegerField(default=0)