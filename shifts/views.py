from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.utils import timezone

from shifts.models import Shift
from shifts.serializers import ShiftSerializer, StartShiftSerializer
from authentication.permissions import IsWorkerUserRole


class ActiveShiftView(APIView):
    """Hozirgi ishchining aktiv smenasi bormi-yo'qligini tekshirish"""
    permission_classes = [IsWorkerUserRole]

    def get(self, request):
        active_shift = Shift.objects.filter(worker=request.user, is_active=True).first()
        if not active_shift:
            return Response({'has_active_shift': False, 'shift': None}, status=status.HTTP_200_OK)

        return Response({
            'has_active_shift': True,
            'shift': ShiftSerializer(active_shift).data
        }, status=status.HTTP_200_OK)


class StartShiftView(APIView):
    """Yangi smena ochish"""
    permission_classes = [IsWorkerUserRole]

    def post(self, request):
        active_shift = Shift.objects.filter(worker=request.user, is_active=True).first()
        if active_shift:
            return Response({'error': "Sizda allaqachon ochiq smena mavjud!"}, status=status.HTTP_400_BAD_REQUEST)

        serializer = StartShiftSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        shift = serializer.save(worker=request.user, is_active=True)
        return Response(ShiftSerializer(shift).data, status=status.HTTP_201_CREATED)


class CloseShiftView(APIView):
    """Smenani yopish va daromad/xarajatlarni yakuniy hisoblash"""
    permission_classes = [IsWorkerUserRole]

    def post(self, request, shift_id):
        try:
            shift = Shift.objects.get(id=shift_id, worker=request.user, is_active=True)
        except Shift.DoesNotExist:
            return Response({'error': "Aktiv smena topilmadi!"}, status=status.HTTP_404_NOT_FOUND)

        # Net profitni qayta hisoblaymiz
        shift.net_profit = shift.total_income - shift.total_expense
        shift.is_active = False
        shift.ended_at = timezone.now()
        shift.save()

        return Response({
            'message': "Smena muvaffaqiyatli yopildi.",
            'shift': ShiftSerializer(shift).data
        }, status=status.HTTP_200_OK)