import uuid
from django.db import models
from shifts.models import Shift

class ExpenseCategory(models.TextChoices):
    WATER = 'water', 'Suv'
    CHEMICALS = 'chemicals', 'Dori-darmon'
    ELECTRICITY = 'electricity', 'Elektr energiyasi'
    OTHER = 'other', 'Boshqa'

class Expense(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    shift = models.ForeignKey(Shift, on_delete=models.CASCADE, related_name='expenses')
    category = models.CharField(max_length=20, choices=ExpenseCategory.choices)
    custom_label = models.CharField(max_length=100, null=True, blank=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)