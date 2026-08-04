from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from rest_framework import status

from shifts.models import Shift

User = get_user_model()


class ShiftFlowTests(APITestCase):
    def setUp(self):
        self.worker = User.objects.create(username='worker1', role='worker')
        self.client.force_authenticate(self.worker)

    def test_active_shift_none_initially(self):
        res = self.client.get('/api/shifts/active/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertFalse(res.data['has_active_shift'])

    def test_start_shift(self):
        res = self.client.post('/api/shifts/start/', {'shift_type': 'shift_1'})
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertTrue(Shift.objects.filter(worker=self.worker, is_active=True).exists())

    def test_cannot_open_two_shifts(self):
        self.client.post('/api/shifts/start/', {'shift_type': 'shift_1'})
        res = self.client.post('/api/shifts/start/', {'shift_type': 'shift_2'})
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_close_shift_computes_net_profit(self):
        shift = Shift.objects.create(worker=self.worker, shift_type='shift_1', is_active=True,
                                     total_income=200000, total_expense=50000)
        res = self.client.post(f'/api/shifts/{shift.id}/close/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        shift.refresh_from_db()
        self.assertFalse(shift.is_active)
        self.assertEqual(shift.net_profit, 150000)
        self.assertIsNotNone(shift.ended_at)
