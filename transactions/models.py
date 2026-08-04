import uuid
from django.db import models
from shifts.models import Shift


class OtherIncome(models.Model):
    """
    Ixtiyoriy (qo'shimcha) kirim — asosiy tashrif narxi va buyum ijarasidan tashqari
    tushgan pul. Masalan: kafe, shkaf ijarasi, fotosurat xizmati va h.k.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    shift = models.ForeignKey(Shift, on_delete=models.CASCADE, related_name='other_incomes')
    label = models.CharField(max_length=100, verbose_name="Kirim izohi")
    amount = models.DecimalField(max_digits=12, decimal_places=2, verbose_name="Summa")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Ixtiyoriy kirim"
        verbose_name_plural = "Ixtiyoriy kirimlar"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.label} — {self.amount}"
