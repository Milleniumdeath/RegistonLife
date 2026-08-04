from decimal import Decimal

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from rest_framework import status

from shifts.models import Shift
from visits.models import Visit, VisitExtraItem
from pool_config.models import ExtraItemCatalog
from expenses.models import Expense
from transactions.models import OtherIncome

User = get_user_model()


class DailyReportTests(APITestCase):
    def setUp(self):
        self.worker = User.objects.create(username='worker1', first_name='Ali', role='worker')
        self.shift = Shift.objects.create(worker=self.worker, shift_type='shift_1', is_active=True)
        item = ExtraItemCatalog.objects.create(name='Baloncha', price=Decimal('10000'))
        v = Visit.objects.create(shift=self.shift, worker=self.worker, num_people=3,
                                 male_count=2, female_count=1, base_price=Decimal('90000'))
        VisitExtraItem.objects.create(visit=v, item=item, quantity=2, subtotal=Decimal('20000'))
        Expense.objects.create(shift=self.shift, category='water', amount=Decimal('50000'))
        OtherIncome.objects.create(shift=self.shift, label='Kafe', amount=Decimal('25000'))

    def test_daily_report_totals(self):
        self.client.force_authenticate(self.worker)
        res = self.client.get('/api/reports/daily/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        s = res.data['summary']
        # 90000 (asosiy) + 20000 (buyum) + 25000 (ixtiyoriy) = 135000
        self.assertEqual(s['total_income'], 135000)
        self.assertEqual(s['total_expense'], 50000)
        self.assertEqual(s['net_profit'], 85000)
        self.assertEqual(s['total_visitors'], 3)

    def test_excel_download(self):
        self.client.force_authenticate(self.worker)
        res = self.client.get('/api/reports/daily/excel/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn('spreadsheetml', res['Content-Type'])
        self.assertTrue(res.content[:2] == b'PK')

    def test_pdf_download(self):
        self.client.force_authenticate(self.worker)
        res = self.client.get('/api/reports/daily/pdf/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res['Content-Type'], 'application/pdf')
        self.assertTrue(res.content[:4] == b'%PDF')

    def test_client_cannot_access_report(self):
        client_user = User.objects.create(username='user1', role='user')
        self.client.force_authenticate(client_user)
        res = self.client.get('/api/reports/daily/')
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_can_view_other_worker_report(self):
        admin = User.objects.create(username='admin1', role='admin')
        self.client.force_authenticate(admin)
        res = self.client.get(f'/api/reports/daily/?worker_id={self.worker.id}')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['summary']['total_income'], 135000)
