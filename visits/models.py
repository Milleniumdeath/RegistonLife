import uuid
from decimal import Decimal
from django.db import models
from django.conf import settings
from shifts.models import Shift
from pool_config.models import ExtraItemCatalog

class Visit(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    shift = models.ForeignKey(Shift, on_delete=models.CASCADE, related_name='visits')
    worker = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    num_people = models.PositiveIntegerField()
    male_count = models.PositiveIntegerField(default=0)
    female_count = models.PositiveIntegerField(default=0)
    entry_time = models.DateTimeField(auto_now_add=True)
    base_price = models.DecimalField(max_digits=12, decimal_places=2)

    # --- Chegirma (ishchi tomonidan beriladi, admin monitoring qiladi) ---
    # discount_amount — haqiqiy chegirma summasi (so'm), hisob-kitob shu asosda.
    # discount_percent — foizda kiritilgan bo'lsa, yozuv uchun saqlanadi (0 = summa bilan).
    # discount_reason — chegirma sababi; hisobotda ko'rinadi, nazorat uchun majburiy.
    discount_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    discount_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    discount_reason = models.CharField(max_length=120, blank=True, default='')

    @property
    def subtotal(self):
        """Chegirmagacha bo'lgan summa: asosiy narx + qo'shimcha buyumlar."""
        extras = sum((ei.subtotal for ei in self.extra_items.all()), Decimal('0'))
        return self.base_price + extras

    @property
    def total(self):
        """Mijoz to'laydigan yakuniy summa (chegirma ayirilgan)."""
        return self.subtotal - (self.discount_amount or Decimal('0'))

class VisitExtraItem(models.Model):
    visit = models.ForeignKey(Visit, on_delete=models.CASCADE, related_name='extra_items')
    item = models.ForeignKey(ExtraItemCatalog, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField(default=1)
    subtotal = models.DecimalField(max_digits=12, decimal_places=2)