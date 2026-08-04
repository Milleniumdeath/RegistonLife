from decimal import Decimal

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from rest_framework import status

from shifts.models import Shift

User = get_user_model()


class OtherIncomeTests(APITestCase):
    def setUp(self):
        self.worker = User.objects.create(username='worker1', role='worker')
        self.client.force_authenticate(self.worker)

    def test_other_income_requires_active_shift(self):
        res = self.client.post('/api/transactions/other-income/', {'label': 'Kafe', 'amount': 25000})
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_other_income_updates_shift_total(self):
        shift = Shift.objects.create(worker=self.worker, shift_type='shift_1', is_active=True)
        res = self.client.post('/api/transactions/other-income/', {'label': 'Kafe', 'amount': 25000})
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        shift.refresh_from_db()
        self.assertEqual(shift.total_income, Decimal('25000'))

    def test_income_journal_lists_entries(self):
        Shift.objects.create(worker=self.worker, shift_type='shift_1', is_active=True)
        self.client.post('/api/transactions/other-income/', {'label': 'Kafe', 'amount': 25000})
        res = self.client.get('/api/transactions/journal/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['total_income'], 25000)
        self.assertEqual(len(res.data['entries']), 1)
