from django.contrib import admin
from bookings.models import Booking, PricingRule


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ('user', 'booking_date', 'start_time', 'num_people',
                    'total_amount', 'advance_amount', 'status', 'created_at')
    list_filter = ('status', 'booking_date')
    search_fields = ('user__username', 'user__email')
    readonly_fields = ('created_at',)
    date_hierarchy = 'booking_date'


@admin.register(PricingRule)
class PricingRuleAdmin(admin.ModelAdmin):
    list_display = ('name', 'day_type', 'price_per_person_per_hour', 'is_active')
    list_editable = ('price_per_person_per_hour', 'is_active')
    list_filter = ('day_type', 'is_active')
