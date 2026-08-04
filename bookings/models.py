import uuid
from enum import Enum

from django.db import models
from django.conf import settings

class BookingStatus(models.TextChoices):
    PENDING = 'pending', 'Kutilmoqda'
    CONFIRMED = 'confirmed', 'Tasdiqlandi'
    REJECTED = 'rejected', 'Rad etildi'
    CANCELLED = 'cancelled', 'Bekor qilindi'

class Booking(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='bookings')
    booking_date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    num_people = models.PositiveIntegerField()
    total_amount = models.DecimalField(max_digits=12, decimal_places=2)
    advance_amount = models.DecimalField(max_digits=12, decimal_places=2) # 10%
    status = models.CharField(max_length=10, choices=BookingStatus.choices, default=BookingStatus.PENDING)
    receipt_image = models.ImageField(upload_to='receipts/', null=True, blank=True)
    worker_card_number = models.CharField(max_length=30, null=True, blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='reviewed_bookings'
    )
    rejection_reason = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

class DayType(str, Enum):
    WEEKDAY = "WEEKDAY"  # Dushanba - Juma
    WEEKEND = "WEEKEND"  # Shanba - Yakshanba

class PricingRule(models.Model):
    """Basseyn narxlari qoidasi"""
    name = models.CharField(max_length=100, verbose_name="Qoida nomi")
    day_type = models.CharField(
        max_length=10,
        choices=[(tag.value, tag.name) for tag in DayType],
        default=DayType.WEEKDAY,
        verbose_name="Kutish kuni"
    )
    price_per_person_per_hour = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name="1 kishi uchun 1 soatlik narx"
    )
    is_active = models.BooleanField(default=True, verbose_name="Faolmi?")

    def __str__(self):
        return f"{self.name} - {self.price_per_person_per_hour} so'm ({self.day_type})"

    class Meta:
        verbose_name = "Narx qoidasi"
        verbose_name_plural = "Narx qoidalari"