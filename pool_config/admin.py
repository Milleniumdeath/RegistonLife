from django.contrib import admin
from pool_config.models import PoolSchedule, ExtraItemCatalog, PaymentSettings


@admin.register(PoolSchedule)
class PoolScheduleAdmin(admin.ModelAdmin):
    list_display = ('day_of_week', 'is_open', 'open_time', 'close_time',
                    'slot_duration_minutes', 'max_capacity_per_slot')
    list_editable = ('is_open', 'open_time', 'close_time', 'max_capacity_per_slot')
    ordering = ('day_of_week',)


@admin.register(ExtraItemCatalog)
class ExtraItemCatalogAdmin(admin.ModelAdmin):
    list_display = ('name', 'price', 'is_active', 'icon_key')
    list_editable = ('price', 'is_active')
    search_fields = ('name',)


@admin.register(PaymentSettings)
class PaymentSettingsAdmin(admin.ModelAdmin):
    list_display = ('card_holder', 'card_number', 'bank_name', 'updated_at')
