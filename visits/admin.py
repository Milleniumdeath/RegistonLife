from django.contrib import admin
from visits.models import Visit, VisitExtraItem


class VisitExtraItemInline(admin.TabularInline):
    model = VisitExtraItem
    extra = 0


@admin.register(Visit)
class VisitAdmin(admin.ModelAdmin):
    list_display = ('worker', 'shift', 'num_people', 'male_count',
                    'female_count', 'base_price', 'entry_time')
    list_filter = ('entry_time',)
    inlines = [VisitExtraItemInline]
    date_hierarchy = 'entry_time'
