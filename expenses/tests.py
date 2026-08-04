from decimal import Decimal

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from rest_framework import status

from shifts.models import Shift

User = get_user_model()


class ExpenseTests(APITestCase):
    def setUp(self):
        self.worker = User.objects.create(username='worker1', role='worker')
        self.client.force_authenticate(self.worker)

    def test_expense_requires_active_shift(self):
        res = self.client.post('/api/expenses/create/', {'category': 'water', 'amount': 50000})
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_expense_updates_shift_total(self):
        shift = Shift.objects.create(worker=self.worker, shift_type='shift_1', is_active=True)
        res = self.client.post('/api/expenses/create/', {
            'category': 'chemicals', 'custom_label': 'Xlor', 'amount': 45000,
        })
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        shift.refresh_from_db()
        self.assertEqual(shift.total_expense, Decimal('45000'))
