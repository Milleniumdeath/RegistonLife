from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions
from django.db import transaction
from django.db.models import Sum

from bookings.models import Booking, BookingStatus, PricingRule
from bookings.serializers import (
    BookingCreateSerializer,
    BookingDetailSerializer,
    UploadReceiptSerializer,
    ReviewBookingSerializer,
    PricingRuleSerializer,
)
from authentication.permissions import IsWorkerUserRole
from pool_config.models import PaymentSettings
from bookings.telegram_bot import send_telegram_notification  # Telegram import qo'shildi


class UserBookingListCreateView(APIView):
    """Mijoz uchun: O'zining bronlarini ko'rish va yangi bron yaratish"""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        bookings = Booking.objects.filter(user=request.user).order_by('-created_at')
        serializer = BookingDetailSerializer(bookings, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request):
        serializer = BookingCreateSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)

        booking_date = serializer.validated_data['booking_date']
        start_time = serializer.validated_data['start_time']
        num_people = serializer.validated_data['num_people']
        schedule = serializer.validated_data['schedule']

        # Atomic Tranzaksiya bilan parallel so'rovlarda xatolik bo'lmasligini ta'minlaymiz
        try:
            with transaction.atomic():
                # Ob'ektlarni bloklab sig'imni qayta tekshiramiz
                existing_booked = Booking.objects.select_for_update().filter(
                    booking_date=booking_date,
                    start_time=start_time,
                    status__in=[BookingStatus.PENDING, BookingStatus.CONFIRMED]
                ).aggregate(total=Sum('num_people'))['total'] or 0

                if existing_booked + num_people > schedule.max_capacity_per_slot:
                    return Response({
                        "error": "Afsuski, aynan shu soniyada boshqa mijoz so'nggi joylarni egalladi. Qayta urinib ko'ring."
                    }, status=status.HTTP_400_BAD_REQUEST)

                booking = serializer.save()

            # Yangi bron yaratilganda adminga xabar yuborish
            try:
                send_telegram_notification(booking, message_type='NEW_BOOKING')
            except Exception as e:
                print(f"Telegram yuborishda xatolik: {e}")

            return Response(BookingDetailSerializer(booking).data, status=status.HTTP_201_CREATED)

        except Exception as e:
            return Response({'error': f"Bron qilishda xatolik yuz berdi: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class UploadReceiptView(APIView):
    """Mijoz uchun: To'lov cheki skrinshotini va ishchining karta raqamini biriktirish"""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, booking_id):
        try:
            booking = Booking.objects.get(id=booking_id, user=request.user)
        except Booking.DoesNotExist:
            return Response({'error': "Bron topilmadi!"}, status=status.HTTP_404_NOT_FOUND)

        serializer = UploadReceiptSerializer(booking, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        # Karta raqamini to'lov sozlamasidan olib, bron bilan birga saqlaymiz (snapshot)
        payment_settings = PaymentSettings.get_active()
        if payment_settings:
            booking.worker_card_number = payment_settings.card_number
        serializer.save()

        # 🚀 TELEGRAM NOTIFICATION: Chek yuklangani haqida adminga xabar va rasm boradi
        try:
            send_telegram_notification(booking, message_type='RECEIPT_UPLOADED')
        except Exception as e:
            print(f"Telegram yuborishda xatolik: {e}")

        return Response({
            'message': "To'lov cheki muvaffaqiyatli yuklandi. Ishchi tasdiqlashini kuting.",
            'booking': BookingDetailSerializer(booking).data
        }, status=status.HTTP_200_OK)


class WorkerPendingBookingsView(APIView):
    """Ishchilar/Admin uchun: Tasdiqlanishi kutilayotgan barcha onlayn bronlar ro'yxati"""
    permission_classes = [IsWorkerUserRole]

    def get(self, request):
        bookings = Booking.objects.filter(status=BookingStatus.PENDING).order_by('created_at')
        serializer = BookingDetailSerializer(bookings, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class ReviewBookingView(APIView):
    """Ishchilar/Admin uchun: Bronni tasdiqlash (CONFIRMED) yoki rad etish (REJECTED)"""
    permission_classes = [IsWorkerUserRole]

    def post(self, request, booking_id):
        try:
            booking = Booking.objects.get(id=booking_id)
        except Booking.DoesNotExist:
            return Response({'error': "Bron topilmadi!"}, status=status.HTTP_404_NOT_FOUND)

        serializer = ReviewBookingSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        new_status = serializer.validated_data['status']
        booking.status = new_status
        booking.reviewed_by = request.user

        if new_status == BookingStatus.REJECTED:
            booking.rejection_reason = serializer.validated_data.get('rejection_reason', "To'lov cheki noto'g'ri")

        booking.save()

        # Bron holati o'zgarganda xabarnoma yuborish
        try:
            send_telegram_notification(booking, message_type='STATUS_UPDATED')
        except Exception as e:
            print(f"Telegram yuborishda xatolik: {e}")

        return Response({
            'message': f"Bron holati '{new_status}' ga o'zgartirildi.",
            'booking': BookingDetailSerializer(booking).data
        }, status=status.HTTP_200_OK)

class PricingRuleView(APIView):
    """Narx qoidalari. GET — ro'yxat (ishchi). POST — yangi qoida (ishchi)."""
    permission_classes = [IsWorkerUserRole]

    def get(self, request):
        rules = PricingRule.objects.all().order_by('day_type')
        return Response(PricingRuleSerializer(rules, many=True).data, status=status.HTTP_200_OK)

    def post(self, request):
        serializer = PricingRuleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class PricingRuleDetailView(APIView):
    """Bitta narx qoidasini yangilash yoki o'chirish (ishchi)."""
    permission_classes = [IsWorkerUserRole]

    def put(self, request, rule_id):
        try:
            rule = PricingRule.objects.get(id=rule_id)
        except PricingRule.DoesNotExist:
            return Response({'error': "Qoida topilmadi"}, status=status.HTTP_404_NOT_FOUND)
        serializer = PricingRuleSerializer(rule, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)

    def delete(self, request, rule_id):
        deleted, _ = PricingRule.objects.filter(id=rule_id).delete()
        if not deleted:
            return Response({'error': "Qoida topilmadi"}, status=status.HTTP_404_NOT_FOUND)
        return Response(status=status.HTTP_204_NO_CONTENT)


from django.shortcuts import render
from django.views.generic import TemplateView

class LandingPageView(TemplateView):
    """Asosiy landing sahifasi"""
    template_name = 'landing/index.html'


class WorkerDashboardView(TemplateView):
    """Ishchilar uchun tasdiqlash paneli sahifasi"""
    template_name = 'worker/pending_bookings.html'