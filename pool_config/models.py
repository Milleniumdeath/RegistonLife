import uuid
from django.db import models

class PoolSchedule(models.Model):
    DAY_NAMES = {
        0: "Yakshanba", 1: "Dushanba", 2: "Seshanba", 3: "Chorshanba",
        4: "Payshanba", 5: "Juma", 6: "Shanba",
    }

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    day_of_week = models.IntegerField(unique=True, help_text="0=Yakshanba, 1=Dushanba...")
    is_open = models.BooleanField(default=True)
    open_time = models.TimeField(default="09:00")
    close_time = models.TimeField(default="21:00")
    slot_duration_minutes = models.IntegerField(default=60)
    max_capacity_per_slot = models.IntegerField(default=20)

    @property
    def day_name(self):
        return self.DAY_NAMES.get(self.day_of_week, f"Kun {self.day_of_week}")

    def __str__(self):
        return f"{self.day_name} ({self.open_time}-{self.close_time})"

class ExtraItemCatalog(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100) # "Baloncha", "Qo'l balonchasi"
    icon_key = models.CharField(max_length=50, null=True, blank=True)
    price = models.DecimalField(max_digits=12, decimal_places=2)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class PaymentSettings(models.Model):
    """
    To'lov sozlamalari (yagona yozuv / singleton). Foydalanuvchiga to'lov oynasida
    ko'rsatiladigan karta raqami shu yerda saqlanadi va admin tomonidan boshqariladi.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    card_number = models.CharField(max_length=30, verbose_name="Karta raqami")
    card_holder = models.CharField(max_length=100, verbose_name="Karta egasi (F.I.O)")
    bank_name = models.CharField(max_length=100, null=True, blank=True, verbose_name="Bank nomi")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "To'lov sozlamasi"
        verbose_name_plural = "To'lov sozlamalari"

    def __str__(self):
        return f"{self.card_holder} — {self.card_number}"

    @classmethod
    def get_active(cls):
        """Joriy (birinchi) to'lov sozlamasini qaytaradi yoki None."""
        return cls.objects.order_by('updated_at').first()