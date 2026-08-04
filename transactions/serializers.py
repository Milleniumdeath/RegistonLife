from rest_framework import serializers
from transactions.models import OtherIncome


class OtherIncomeSerializer(serializers.ModelSerializer):
    class Meta:
        model = OtherIncome
        fields = ['id', 'shift', 'label', 'amount', 'created_at']
        read_only_fields = ['id', 'shift', 'created_at']
