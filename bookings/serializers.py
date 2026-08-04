from rest_framework import serializers
from bookings.models import Booking, BookingStatus, PricingRule
from pool_config.models import PoolSchedule
from authentication.serializers import UserSerializer
from django.db.models import Sum
from django.utils import timezone
from bookings.services import calculate_booking_price


class PricingRuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = PricingRule
        fields = ['id', 'name', 'day_type', 'price_per_person_per_hour', 'is_active']

class BookingCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Booking
        fields = [
            'id', 'booking_date', 'start_time', 'end_time',
            'num_people', 'total_amount', 'advance_amount',
            'status', 'created_at'
        ]
        read_only_fields = ['id', 'total_amount', 'advance_amount', 'status', 'created_at']

    def validate(self, attrs):
        booking_date = attrs['booking_date']
        start_time_obj = attrs['start_time']
        start_time = start_time_obj.strftime('%H:%M') if hasattr(start_time_obj, 'strftime') else str(start_time_obj)
        num_people = attrs['num_people']

        # O'tib ketgan sana/vaqtga bron qilishni taqiqlaymiz
        now = timezone.localtime()
        if booking_date < now.date():
            raise serializers.ValidationError({
                "booking_date": "O'tib ketgan sanaga bron qilib bo'lmaydi."
            })
        if booking_date == now.date() and start_time_obj <= now.time():
            raise serializers.ValidationError({
                "start_time": "Bu vaqt allaqachon o'tib ketgan — keyingi vaqtlardan birini tanlang."
            })

        # Hafta kunini topish (Django/Python weekday: Mon=0...Sun=6, agar sizda Mon=1 bo'lsa moslashtiriladi)
        weekday = (booking_date.weekday() + 1) % 7
        schedule = PoolSchedule.objects.filter(day_of_week=weekday, is_open=True).first()

        if not schedule:
            raise serializers.ValidationError({"booking_date": "Tanlangan kunda basseyn ishlamaydi."})

        # Bronlar sig'imini dastlabki tekshirish
        existing_booked = Booking.objects.filter(
            booking_date=booking_date,
            start_time=start_time,
            status__in=[BookingStatus.PENDING, BookingStatus.CONFIRMED]
        ).aggregate(total=Sum('num_people'))['total'] or 0

        available_capacity = schedule.max_capacity_per_slot - existing_booked
        if num_people > available_capacity:
            raise serializers.ValidationError({
                "num_people": f"Tanlangan slotda yetarli bo'sh joy yo'q. Qolgan joy: {available_capacity} kishi."
            })

        attrs['schedule'] = schedule
        return attrs

    def create(self, validated_data):
        request = self.context.get('request')
        # validate() da qo'shilgan yordamchi 'schedule' Booking maydoni emas — olib tashlaymiz
        validated_data.pop('schedule', None)

        booking_date = validated_data['booking_date']
        num_people = validated_data['num_people']

        # Dinamik narx hisoblash servisidan foydalanamiz
        price_data = calculate_booking_price(booking_date, num_people)

        booking = Booking.objects.create(
            user=request.user,
            total_amount=price_data['total_amount'],
            advance_amount=price_data['advance_amount'],
            **validated_data
        )
        return booking


class BookingDetailSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    reviewed_by = UserSerializer(read_only=True)

    class Meta:
        model = Booking
        fields = '__all__'


class UploadReceiptSerializer(serializers.ModelSerializer):
    class Meta:
        model = Booking
        # Karta raqami mijoz tomonidan kiritilmaydi — u to'lov sozlamasidan
        # avtomatik yoziladi (view ichida). Mijoz faqat chek rasmini yuklaydi.
        fields = ['receipt_image']

    def validate_receipt_image(self, value):
        if not value:
            raise serializers.ValidationError("To'lov chekining rasmi yuklanishi shart.")
        return value


class ReviewBookingSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=[BookingStatus.CONFIRMED, BookingStatus.REJECTED])
    rejection_reason = serializers.CharField(required=False, allow_blank=True)