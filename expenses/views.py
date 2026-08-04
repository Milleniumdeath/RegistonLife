from decimal import Decimal
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.db import transaction

from expenses.models import Expense
from expenses.serializers import ExpenseSerializer
from shifts.models import Shift
from authentication.permissions import IsWorkerUserRole


class CreateExpenseView(APIView):
    """Smena davomida xarajat/chiqim kiritish"""
    permission_classes = [IsWorkerUserRole]

    def post(self, request):
        active_shift = Shift.objects.filter(worker=request.user, is_active=True).first()
        if not active_shift:
            return Response({'error': "Xarajat kiritish uchun avval smenani oching!"},
                            status=status.HTTP_400_BAD_REQUEST)

        serializer = ExpenseSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        amount = serializer.validated_data['amount']

        with transaction.atomic():
            expense = serializer.save(shift=active_shift)

            # Smena xarajatlar summasini yangilaymiz
            active_shift.total_expense += amount
            active_shift.save()

        return Response({
            'message': "Xarajat muvaffaqiyatli saqlandi",
            'expense': ExpenseSerializer(expense).data
        }, status=status.HTTP_201_CREATED)