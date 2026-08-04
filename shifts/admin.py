from django.contrib import admin
from shifts.models import Shift


@admin.register(Shift)
class ShiftAdmin(admin.ModelAdmin):
    list_display = ('worker', 'shift_type', 'started_at', 'ended_at', 'is_active',
                    'total_income', 'total_expense', 'net_profit', 'total_visitors')
    list_filter = ('shift_type', 'is_active')
    search_fields = ('worker__username',)
    date_hierarchy = 'started_at'
