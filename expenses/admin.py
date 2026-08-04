from django.contrib import admin
from expenses.models import Expense


@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ('shift', 'category', 'custom_label', 'amount', 'created_at')
    list_filter = ('category', 'created_at')
    date_hierarchy = 'created_at'
