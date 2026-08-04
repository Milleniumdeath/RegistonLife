import io
import shutil
import tempfile
from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from rest_framework.test import APITestCase
from rest_framework import status

_TEST_MEDIA = tempfile.mkdtemp()

from bookings.models import Booking, BookingStatus, PricingRule
from pool_config.models import PoolSchedule, PaymentSettings

User = get_user_model()


def make_image_bytes():
    from PIL import Image
    buf = io.BytesIO()
    Image.new('RGB', (10, 10), (0, 128, 255)).save(buf, 'PNG')
    return buf.getvalue()


class BookingCreateTests(APITestCase):
    # Bronlar faqat kelajakka qilinadi — testlar kun davomida beqaror
    # bo'lmasligi uchun ertangi sanadan foydalanamiz.
    TOMORROW = None

    def setUp(self):
        self.TOMORROW = (date.today() + timedelta(days=1)).isoformat()
        # Barcha 7 kun ochiq — istalgan sana ishlashi uchun
        for d in range(7):
            PoolSchedule.objects.create(day_of_week=d, is_open=True, max_capacity_per_slot=20)
        self.user = User.objects.create(username='user1', role='user', phone_number='+998900000000')
        self.client.force_authenticate(self.user)

    def test_create_booking_computes_price_and_advance(self):
        """Kritik: ikkita create() bug'idan keyin bron yaratish ishlashi kerak."""
        res = self.client.post('/api/bookings/my-bookings/', {
            'booking_date': self.TOMORROW,
            'start_time': '10:00', 'end_time': '11:00', 'num_people': 4,
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_201_CREATED, res.data)
        booking = Booking.objects.get(id=res.data['id'])
        self.assertEqual(booking.total_amount, Decimal('120000'))   # 4 * 30000
        self.assertEqual(booking.advance_amount, Decimal('12000'))  # 10%
        self.assertEqual(booking.status, BookingStatus.PENDING)

    def test_capacity_exceeded_rejected(self):
        res = self.client.post('/api/bookings/my-bookings/', {
            'booking_date': self.TOMORROW,
            'start_time': '10:00', 'end_time': '11:00', 'num_people': 25,  # sig'im 20
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('num_people', res.data)   # aynan sig'im sababli rad etilgan

    def test_pricing_rule_applied(self):
        tomorrow = date.today() + timedelta(days=1)
        day_type = 'WEEKEND' if tomorrow.weekday() in (5, 6) else 'WEEKDAY'
        PricingRule.objects.create(name='Test', day_type=day_type,
                                   price_per_person_per_hour=Decimal('50000'), is_active=True)
        res = self.client.post('/api/bookings/my-bookings/', {
            'booking_date': self.TOMORROW,
            'start_time': '12:00', 'end_time': '13:00', 'num_people': 2,
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        booking = Booking.objects.get(id=res.data['id'])
        self.assertEqual(booking.total_amount, Decimal('100000'))  # 2 * 50000

    # ---------- O'tib ketgan sana/vaqt ----------

    def test_past_date_rejected(self):
        yesterday = (date.today() - timedelta(days=1)).isoformat()
        res = self.client.post('/api/bookings/my-bookings/', {
            'booking_date': yesterday,
            'start_time': '10:00', 'end_time': '11:00', 'num_people': 2,
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('booking_date', res.data)

    def test_past_time_today_rejected(self):
        """Bugungi allaqachon o'tib ketgan soatga bron qilib bo'lmaydi."""
        from django.utils import timezone
        now = timezone.localtime()
        if now.hour == 0:
            self.skipTest("Yarim tunda tekshirib bo'lmaydi")
        past_hour = f"{now.hour - 1:02d}:00"
        res = self.client.post('/api/bookings/my-bookings/', {
            'booking_date': date.today().isoformat(),
            'start_time': past_hour, 'end_time': f"{now.hour:02d}:00", 'num_people': 2,
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('start_time', res.data)


@override_settings(MEDIA_ROOT=_TEST_MEDIA)
class ReceiptAndReviewTests(APITestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(_TEST_MEDIA, ignore_errors=True)

    def setUp(self):
        for d in range(7):
            PoolSchedule.objects.create(day_of_week=d, is_open=True, max_capacity_per_slot=20)
        self.user = User.objects.create(username='user1', role='user', phone_number='+998900000000')
        self.worker = User.objects.create(username='worker1', role='worker')
        self.booking = Booking.objects.create(
            user=self.user, booking_date=date.today(), start_time='10:00', end_time='11:00',
            num_people=2, total_amount=Decimal('60000'), advance_amount=Decimal('6000'),
        )

    def test_receipt_upload_sets_card_from_settings(self):
        """Kritik: karta raqami mijozdan emas, PaymentSettings'dan yoziladi."""
        PaymentSettings.objects.create(card_number='8600 1111 2222 3333', card_holder='TEST')
        self.client.force_authenticate(self.user)
        img = SimpleUploadedFile('chek.png', make_image_bytes(), content_type='image/png')
        res = self.client.post(f'/api/bookings/{self.booking.id}/upload-receipt/',
                               {'receipt_image': img}, format='multipart')
        self.assertEqual(res.status_code, status.HTTP_200_OK, res.data)
        self.booking.refresh_from_db()
        self.assertTrue(self.booking.receipt_image)
        self.assertEqual(self.booking.worker_card_number, '8600 1111 2222 3333')

    def test_worker_confirms_booking_lowercase_status(self):
        """Kritik: status kichik harfda ('confirmed') qabul qilinishi kerak."""
        self.client.force_authenticate(self.worker)
        res = self.client.post(f'/api/bookings/worker/{self.booking.id}/review/',
                               {'status': 'confirmed'}, format='json')
        self.assertEqual(res.status_code, status.HTTP_200_OK, res.data)
        self.booking.refresh_from_db()
        self.assertEqual(self.booking.status, BookingStatus.CONFIRMED)
        self.assertEqual(self.booking.reviewed_by, self.worker)

    def test_client_cannot_access_pending_list(self):
        self.client.force_authenticate(self.user)
        res = self.client.get('/api/bookings/worker/pending/')
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)


class PricingRuleEndpointTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create(username='admin1', role='admin')
        self.worker = User.objects.create(username='worker1', role='worker')

    def test_worker_can_list_and_create(self):
        """Narx qoidalari boshqaruvi admindan ishchiga o'tkazilgan."""
        self.client.force_authenticate(self.worker)
        self.assertEqual(self.client.get('/api/bookings/pricing/').status_code, status.HTTP_200_OK)
        res = self.client.post('/api/bookings/pricing/', {
            'name': 'X', 'day_type': 'WEEKDAY', 'price_per_person_per_hour': 30000, 'is_active': True,
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)

    def test_client_cannot_touch_pricing(self):
        client_user = User.objects.create(username='user1', role='user')
        self.client.force_authenticate(client_user)
        self.assertEqual(self.client.get('/api/bookings/pricing/').status_code,
                         status.HTTP_403_FORBIDDEN)

    def test_admin_creates_and_updates_rule(self):
        self.client.force_authenticate(self.admin)
        res = self.client.post('/api/bookings/pricing/', {
            'name': 'Ish kunlari', 'day_type': 'WEEKDAY',
            'price_per_person_per_hour': 30000, 'is_active': True,
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        rule_id = res.data['id']
        res2 = self.client.put(f'/api/bookings/pricing/{rule_id}/',
                               {'price_per_person_per_hour': 45000}, format='json')
        self.assertEqual(res2.status_code, status.HTTP_200_OK)
        self.assertEqual(PricingRule.objects.get(id=rule_id).price_per_person_per_hour, Decimal('45000'))
