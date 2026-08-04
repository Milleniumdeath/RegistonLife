from rest_framework import serializers
from shifts.models import Shift
from authentication.serializers import UserSerializer

class ShiftSerializer(serializers.ModelSerializer):
    worker = UserSerializer(read_only=True)

    class Meta:
        model = Shift
        fields = [
            'id', 'worker', 'shift_type', 'started_at', 'ended_at',
            'is_active', 'total_income', 'total_expense', 'net_profit', 'total_visitors'
        ]
        read_only_fields = ['id', 'started_at', 'ended_at', 'is_active', 'total_income', 'total_expense', 'net_profit', 'total_visitors']


class StartShiftSerializer(serializers.ModelSerializer):
    class Meta:
        model = Shift
        fields = ['shift_type']