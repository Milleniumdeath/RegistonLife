from django.contrib import admin
from transactions.models import OtherIncome


@admin.register(OtherIncome)
class OtherIncomeAdmin(admin.ModelAdmin):
    list_display = ('label', 'amount', 'shift', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('label',)
    date_hierarchy = 'created_at'
