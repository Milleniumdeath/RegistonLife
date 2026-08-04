from rest_framework import serializers
from pool_config.models import PoolSchedule, ExtraItemCatalog, PaymentSettings
from django.utils import timezone


class PaymentSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = PaymentSettings
        fields = ['id', 'card_number', 'card_holder', 'bank_name', 'updated_at']
        read_only_fields = ['id', 'updated_at']

class PoolScheduleSerializer(serializers.ModelSerializer):
    class Meta:
        model = PoolSchedule
        fields = ['id', 'day_of_week', 'is_open', 'open_time', 'close_time', 'slot_duration_minutes', 'max_capacity_per_slot']


class ExtraItemCatalogSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExtraItemCatalog
        fields = ['id', 'name', 'icon_key', 'price', 'is_active']


class AvailableSlotSerializer(serializers.Serializer):
    start_time = serializers.CharField()
    end_time = serializers.CharField()
    max_capacity = serializers.IntegerField()
    booked_count = serializers.IntegerField()
    available_capacity = serializers.IntegerField()
    is_available = serializers.BooleanField()