from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import override_settings
from rest_framework.test import APITestCase
from rest_framework import status

User = get_user_model()


class RolePermissionTests(APITestCase):
    """Rol asosidagi huquqlarni tekshirish."""

    def setUp(self):
        self.admin = User.objects.create(username='admin1', role='admin')
        self.worker = User.objects.create(username='worker1', role='worker')
        self.client_user = User.objects.create(username='user1', role='user')

    def test_profile_requires_auth(self):
        res = self.client.get('/api/auth/me/')
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_profile_returns_current_user(self):
        self.client.force_authenticate(self.client_user)
        res = self.client.get('/api/auth/me/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['username'], 'user1')
        self.assertEqual(res.data['role'], 'user')

    def test_admin_only_endpoint_blocks_worker(self):
        self.client.force_authenticate(self.worker)
        res = self.client.get('/api/reports/dashboard/')
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_only_endpoint_allows_admin(self):
        self.client.force_authenticate(self.admin)
        res = self.client.get('/api/reports/dashboard/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_worker_endpoint_blocks_client(self):
        self.client.force_authenticate(self.client_user)
        res = self.client.get('/api/shifts/active/')
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)


class DevLoginRemovedTests(APITestCase):
    """Demo (dev) kirish butunlay olib tashlangan — faqat Google orqali kiriladi."""

    @override_settings(DEBUG=True)
    def test_dev_login_endpoint_no_longer_exists(self):
        res = self.client.post('/api/auth/dev-login/', {'role': 'admin'}, format='json')
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)


class GoogleAuthModeTests(APITestCase):
    """Kirish va ro'yxatdan o'tish alohida rejimlar."""

    def test_login_mode_rejects_unknown_account(self):
        # Yaroqsiz token bo'lsa ham, avval token tekshiruvidan o'tmaydi:
        # bu yerda faqat endpoint mavjudligini va JSON xato qaytarishini tekshiramiz.
        res = self.client.post('/api/auth/google/',
                               {'id_token': 'invalid', 'mode': 'login'}, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('error', res.data)

    def test_id_token_is_required(self):
        res = self.client.post('/api/auth/google/', {'mode': 'login'}, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)


class GoogleRedirectCallbackTests(APITestCase):
    """iOS PWA uchun redirect oqimi (Google form-POST qiladi)."""

    LOGIN_URL = '/api/auth/google/callback/login/'
    REGISTER_URL = '/api/auth/google/callback/register/'
    CSRF = 'csrf-token-abc'
    PROFILE = {'email': 'yangi@gmail.com', 'sub': '12345',
               'given_name': 'Yangi', 'family_name': 'Mijoz', 'picture': ''}

    def _post(self, url, csrf_cookie=CSRF, csrf_body=CSRF, credential='fake'):
        if csrf_cookie is not None:
            self.client.cookies['g_csrf_token'] = csrf_cookie
        data = {}
        if credential is not None:
            data['credential'] = credential
        if csrf_body is not None:
            data['g_csrf_token'] = csrf_body
        return self.client.post(url, data)   # form-encoded, Google shunday yuboradi

    def test_csrf_mismatch_rejected(self):
        res = self._post(self.LOGIN_URL, csrf_cookie='aaa', csrf_body='bbb')
        self.assertEqual(res.status_code, 400)
        self.assertContains(res, 'Xavfsizlik', status_code=400)

    def test_missing_csrf_cookie_rejected(self):
        res = self._post(self.LOGIN_URL, csrf_cookie=None)
        self.assertEqual(res.status_code, 400)

    def test_missing_credential_rejected(self):
        res = self._post(self.LOGIN_URL, credential=None)
        self.assertEqual(res.status_code, 400)

    def test_invalid_token_rejected(self):
        # Haqiqiy Google tekshiruvi ValueError beradi
        res = self._post(self.LOGIN_URL)
        self.assertEqual(res.status_code, 400)

    def test_unknown_mode_is_404(self):
        self.client.cookies['g_csrf_token'] = self.CSRF
        res = self.client.post('/api/auth/google/callback/hacker/',
                               {'credential': 'x', 'g_csrf_token': self.CSRF})
        self.assertEqual(res.status_code, 404)

    @patch('authentication.views.id_token.verify_oauth2_token')
    def test_login_mode_rejects_unregistered_account(self, verify):
        verify.return_value = self.PROFILE
        res = self._post(self.LOGIN_URL)
        self.assertEqual(res.status_code, 400)
        # Apostrof HTML'da &#x27; ko'rinishida chiqadi — sarlavha bo'yicha tekshiramiz
        self.assertContains(res, 'Kirish amalga oshmadi', status_code=400)
        self.assertFalse(User.objects.filter(email=self.PROFILE['email']).exists())

    @patch('authentication.views.id_token.verify_oauth2_token')
    def test_register_mode_creates_user_and_returns_tokens(self, verify):
        verify.return_value = self.PROFILE
        res = self._post(self.REGISTER_URL)
        self.assertEqual(res.status_code, 200)
        user = User.objects.get(email=self.PROFILE['email'])
        self.assertEqual(user.role, 'user')
        # Sahifa tokenlarni va yo'naltirishni o'z ichiga oladi
        self.assertContains(res, 'auth-tokens')
        self.assertContains(res, 'auth-user')
        self.assertContains(res, '/profile/')

    @patch('authentication.views.id_token.verify_oauth2_token')
    def test_login_mode_signs_in_existing_user(self, verify):
        User.objects.create(username=self.PROFILE['email'], email=self.PROFILE['email'], role='user')
        verify.return_value = self.PROFILE
        res = self._post(self.LOGIN_URL)
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'auth-tokens')
        self.assertEqual(User.objects.filter(email=self.PROFILE['email']).count(), 1)

    @patch('authentication.views.id_token.verify_oauth2_token')
    def test_worker_redirected_to_worker_panel(self, verify):
        User.objects.create(username=self.PROFILE['email'], email=self.PROFILE['email'], role='worker')
        verify.return_value = self.PROFILE
        res = self._post(self.LOGIN_URL)
        self.assertContains(res, '/worker/dashboard/')


class AcceptTermsTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create(username='newuser', role='user')

    def test_accept_terms_saves_phone_and_timestamp(self):
        self.client.force_authenticate(self.user)
        res = self.client.post('/api/auth/accept-terms/', {'phone_number': '+998901112233'})
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertEqual(self.user.phone_number, '+998901112233')
        self.assertIsNotNone(self.user.terms_accepted_at)
