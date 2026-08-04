from rest_framework import serializers
from expenses.models import Expense

class ExpenseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Expense
        fields = ['id', 'shift', 'category', 'custom_label', 'amount', 'created_at']
        read_only_fields = ['id', 'shift', 'created_at']