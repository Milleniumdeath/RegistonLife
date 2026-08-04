import uuid
from decimal import Decimal

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from rest_framework import status

from shifts.models import Shift
from pool_config.models import ExtraItemCatalog

User = get_user_model()


class VisitTests(APITestCase):
    def setUp(self):
        self.worker = User.objects.create(username='worker1', role='worker')
        self.client.force_authenticate(self.worker)
        self.item = ExtraItemCatalog.objects.create(name='Baloncha', price=Decimal('10000'))

    def test_visit_requires_active_shift(self):
        res = self.client.post('/api/visits/create/', {'num_people': 2, 'base_price': 30000}, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_visit_updates_shift_totals_with_extra_items(self):
        shift = Shift.objects.create(worker=self.worker, shift_type='shift_1', is_active=True)
        res = self.client.post('/api/visits/create/', {
            'num_people': 3, 'male_count': 2, 'female_count': 1, 'base_price': 30000,
            'extra_items': [{'item_id': str(self.item.id), 'quantity': 2}],
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        shift.refresh_from_db()
        # 3*30000 (asosiy) + 2*10000 (buyum) = 110000
        self.assertEqual(shift.total_income, Decimal('110000'))
        self.assertEqual(shift.total_visitors, 3)

    def test_visit_invalid_item_returns_400(self):
        Shift.objects.create(worker=self.worker, shift_type='shift_1', is_active=True)
        res = self.client.post('/api/visits/create/', {
            'num_people': 1, 'base_price': 30000,
            'extra_items': [{'item_id': str(uuid.uuid4()), 'quantity': 1}],
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    # ---------- Jins taqsimoti ----------

    def test_gender_counts_cannot_exceed_total(self):
        Shift.objects.create(worker=self.worker, shift_type='shift_1', is_active=True)
        res = self.client.post('/api/visits/create/', {
            'num_people': 5, 'male_count': 2, 'female_count': 4, 'base_price': 30000,
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('male_count', res.data)

    # ---------- Chegirma ----------

    def test_percent_discount_applied_to_subtotal(self):
        shift = Shift.objects.create(worker=self.worker, shift_type='shift_1', is_active=True)
        res = self.client.post('/api/visits/create/', {
            'num_people': 3, 'base_price': 30000,
            'extra_items': [{'item_id': str(self.item.id), 'quantity': 2}],
            'discount_percent': 10, 'discount_reason': 'Doimiy mijoz',
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        # 90000 + 20000 = 110000; 10% = 11000 chegirma -> 99000
        self.assertEqual(Decimal(res.data['visit']['discount_amount']), Decimal('11000.00'))
        self.assertEqual(Decimal(res.data['visit']['total']), Decimal('99000.00'))
        shift.refresh_from_db()
        self.assertEqual(shift.total_income, Decimal('99000'))

    def test_fixed_amount_discount(self):
        shift = Shift.objects.create(worker=self.worker, shift_type='shift_1', is_active=True)
        res = self.client.post('/api/visits/create/', {
            'num_people': 2, 'base_price': 30000,
            'discount_amount': 15000, 'discount_reason': 'Aksiya',
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        shift.refresh_from_db()
        self.assertEqual(shift.total_income, Decimal('45000'))  # 60000 - 15000

    def test_discount_requires_reason(self):
        Shift.objects.create(worker=self.worker, shift_type='shift_1', is_active=True)
        res = self.client.post('/api/visits/create/', {
            'num_people': 2, 'base_price': 30000, 'discount_percent': 10,
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('discount_reason', res.data)

    def test_discount_cannot_exceed_total(self):
        Shift.objects.create(worker=self.worker, shift_type='shift_1', is_active=True)
        res = self.client.post('/api/visits/create/', {
            'num_people': 1, 'base_price': 30000,
            'discount_amount': 50000, 'discount_reason': 'Xato',
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_no_discount_keeps_full_price(self):
        shift = Shift.objects.create(worker=self.worker, shift_type='shift_1', is_active=True)
        res = self.client.post('/api/visits/create/', {
            'num_people': 2, 'base_price': 30000,
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        shift.refresh_from_db()
        self.assertEqual(shift.total_income, Decimal('60000'))
