from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions
from rest_framework_simplejwt.tokens import RefreshToken
from google.oauth2 import id_token
from google.auth.transport import requests as google_requests
from django.conf import settings
from django.contrib.auth import get_user_model
from django.shortcuts import render
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import csrf_exempt
from authentication.serializers import (
    UserSerializer, GoogleAuthSerializer, AcceptTermsSerializer, AdminUserSerializer,
)
from authentication.models import UserRole
from authentication.permissions import IsAdminUserRole

User = get_user_model()


class GoogleAuthError(Exception):
    """Google orqali kirishda kutilgan xatolik (foydalanuvchiga ko'rsatiladi)."""
    def __init__(self, message, code=''):
        super().__init__(message)
        self.message = message
        self.code = code


def resolve_google_user(user_info, mode):
    """Tasdiqlangan Google token ma'lumotidan foydalanuvchini topadi/yaratadi.

    mode='login'    → faqat mavjud hisob kiradi, yangi yaratilmaydi.
    mode='register' → hisob bo'lmasa yaratiladi.
    Popup (JSON) va redirect (iOS) oqimlari shu funksiyani birga ishlatadi.
    """
    email = user_info.get('email')
    if not email:
        raise GoogleAuthError("Google token ichida email topilmadi!")

    google_id = user_info.get('sub')
    avatar_url = user_info.get('picture', '')

    user = User.objects.filter(email=email).first()
    if user is None:
        if mode == 'login':
            raise GoogleAuthError(
                "Bu Google hisobi hali ro'yxatdan o'tmagan. Iltimos, avval ro'yxatdan o'ting.",
                code='not_registered',
            )
        user = User.objects.create(
            username=email,
            email=email,
            first_name=user_info.get('given_name', ''),
            last_name=user_info.get('family_name', ''),
            google_id=google_id,
            avatar_url=avatar_url,
        )
        return user, True

    # Mavjud foydalanuvchining Google ma'lumotlarini yangilab qo'yamiz
    if user.google_id != google_id or user.avatar_url != avatar_url:
        user.google_id = google_id
        user.avatar_url = avatar_url
        user.save(update_fields=['google_id', 'avatar_url'])
    return user, False


def issue_tokens(user):
    refresh = RefreshToken.for_user(user)
    return {'refresh': str(refresh), 'access': str(refresh.access_token)}


def role_home(role):
    """Kirishdan keyingi sahifa (base.html dagi loginDestination bilan bir xil)."""
    return {'admin': '/manage/', 'worker': '/worker/dashboard/'}.get(role, '/profile/')


class GoogleLoginView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = GoogleAuthSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        token = serializer.validated_data['id_token']

        try:
            # Google ID Tokenni tekshiramiz. client_id (audience) berilgan bo'lsa,
            # token aynan shu ilova uchun berilganini ham tekshiradi.
            audience = settings.GOOGLE_OAUTH_CLIENT_ID or None
            user_info = id_token.verify_oauth2_token(token, google_requests.Request(), audience)

            try:
                user, created = resolve_google_user(user_info, request.data.get('mode', 'login'))
            except GoogleAuthError as e:
                code = status.HTTP_404_NOT_FOUND if e.code == 'not_registered' else status.HTTP_400_BAD_REQUEST
                return Response({'error': e.message, 'code': e.code}, status=code)

            return Response({
                'user': UserSerializer(user).data,
                'tokens': issue_tokens(user),
                'is_terms_accepted': bool(user.terms_accepted_at),
                'is_new_user': created
            }, status=status.HTTP_200_OK)

        except ValueError:
            return Response({'error': "Google Token haqiqiy emas yoki muddati o'tgan!"}, status=status.HTTP_400_BAD_REQUEST)


@method_decorator(csrf_exempt, name='dispatch')
class GoogleRedirectCallbackView(View):
    """
    Google Identity Services `ux_mode: 'redirect'` uchun qaytish nuqtasi.

    Nega kerak: iOS'da bosh ekranga o'rnatilgan PWA ichida popup oynasi
    ochilganda `window.opener` bo'sh bo'ladi va Google javobi ilovaga qaytmaydi.
    Redirect rejimida Google to'g'ridan-to'g'ri shu manzilga form-POST qiladi.

    Google Cloud'da "Authorized redirect URIs" ga qo'shilishi shart:
        <domen>/api/auth/google/callback/login/
        <domen>/api/auth/google/callback/register/
    """

    def post(self, request, mode):
        # 1) Google'ning double-submit CSRF himoyasi:
        #    so'rov tanasidagi token cookie'dagi bilan mos bo'lishi kerak.
        body_token = request.POST.get('g_csrf_token')
        cookie_token = request.COOKIES.get('g_csrf_token')
        if not body_token or not cookie_token or body_token != cookie_token:
            return self._fail(request, "Xavfsizlik tekshiruvidan o'tmadi. Qaytadan urinib ko'ring.")

        credential = request.POST.get('credential')
        if not credential:
            return self._fail(request, "Google javobi to'liq emas.")

        try:
            user_info = id_token.verify_oauth2_token(
                credential, google_requests.Request(), settings.GOOGLE_OAUTH_CLIENT_ID or None
            )
        except ValueError:
            return self._fail(request, "Google token haqiqiy emas yoki muddati o'tgan.")

        try:
            user, _ = resolve_google_user(user_info, mode)
        except GoogleAuthError as e:
            return self._fail(request, e.message)

        return render(request, 'auth/google_callback.html', {
            'ok': True,
            'tokens': issue_tokens(user),
            'user_json': UserSerializer(user).data,
            'redirect_to': role_home(user.role),
        })

    def _fail(self, request, message):
        return render(request, 'auth/google_callback.html',
                      {'ok': False, 'error': message}, status=400)


class AcceptTermsView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = AcceptTermsSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.update(request.user, serializer.validated_data)

        return Response({
            'message': "Shartlar qabul qilindi va telefon raqam saqlandi",
            'user': UserSerializer(request.user).data
        }, status=status.HTTP_200_OK)


class AdminWorkerManageView(APIView):
    """
    Admin uchun: ishchilarni boshqarish.
    GET  — barcha ishchilar ro'yxati.
    POST — {email} bo'yicha mavjud foydalanuvchini ishchi qilib tayinlash (qabul qilish).
           (Kirish faqat Google orqali bo'lgani uchun foydalanuvchi avval tizimga
            kirgan bo'lishi shart.)
    """
    permission_classes = [IsAdminUserRole]

    def get(self, request):
        workers = User.objects.filter(role=UserRole.WORKER).order_by('-date_joined')
        return Response({
            'count': workers.count(),
            'workers': AdminUserSerializer(workers, many=True).data,
        }, status=status.HTTP_200_OK)

    def post(self, request):
        email = (request.data.get('email') or '').strip().lower()
        if not email:
            return Response({'error': "Email kiritilishi shart"}, status=status.HTTP_400_BAD_REQUEST)

        user = User.objects.filter(email__iexact=email).first()
        if not user:
            return Response(
                {'error': "Bunday email bilan foydalanuvchi topilmadi. "
                          "U avval Google orqali tizimga kirishi kerak."},
                status=status.HTTP_404_NOT_FOUND,
            )
        if user.role == UserRole.ADMIN:
            return Response({'error': "Administratorni ishchiga o'zgartirib bo'lmaydi"},
                            status=status.HTTP_400_BAD_REQUEST)
        if user.role == UserRole.WORKER:
            return Response({'error': "Bu foydalanuvchi allaqachon ishchi"},
                            status=status.HTTP_400_BAD_REQUEST)

        user.role = UserRole.WORKER
        user.save(update_fields=['role'])
        return Response({
            'message': f"{user.email} ishchi sifatida qabul qilindi",
            'worker': AdminUserSerializer(user).data,
        }, status=status.HTTP_200_OK)


class AdminWorkerFireView(APIView):
    """Admin uchun: ishchini bo'shatish (roli oddiy foydalanuvchiga qaytadi)."""
    permission_classes = [IsAdminUserRole]

    def post(self, request, worker_id):
        worker = User.objects.filter(id=worker_id).first()
        if not worker:
            return Response({'error': "Ishchi topilmadi"}, status=status.HTTP_404_NOT_FOUND)
        if worker.role != UserRole.WORKER:
            return Response({'error': "Bu foydalanuvchi ishchi emas"},
                            status=status.HTTP_400_BAD_REQUEST)

        worker.role = UserRole.USER
        worker.save(update_fields=['role'])
        return Response({'message': f"{worker.email} ishchilikdan bo'shatildi"},
                        status=status.HTTP_200_OK)


class AdminCustomerListView(APIView):
    """
    Admin uchun: mijozlar (role=user) ro'yxati, sahifalab (har sahifada 10 ta).
    ?page=N — sahifa raqami (standart 1).
    """
    permission_classes = [IsAdminUserRole]
    PAGE_SIZE = 10

    def get(self, request):
        try:
            page = max(1, int(request.query_params.get('page', 1)))
        except (TypeError, ValueError):
            page = 1

        qs = User.objects.filter(role=UserRole.USER).order_by('-date_joined')
        total = qs.count()
        total_pages = max(1, (total + self.PAGE_SIZE - 1) // self.PAGE_SIZE)
        start = (page - 1) * self.PAGE_SIZE
        end = start + self.PAGE_SIZE

        return Response({
            'count': total,
            'page': page,
            'total_pages': total_pages,
            'page_size': self.PAGE_SIZE,
            'customers': AdminUserSerializer(qs[start:end], many=True).data,
        }, status=status.HTTP_200_OK)


class UserProfileView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        serializer = UserSerializer(request.user)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def patch(self, request):
        """Profilni tahrirlash — hozircha telefon raqamni yangilash."""
        phone = request.data.get('phone_number')
        first_name = request.data.get('first_name')
        if phone is not None:
            request.user.phone_number = phone
        if first_name is not None:
            request.user.first_name = first_name
        request.user.save(update_fields=['phone_number', 'first_name'])
        return Response({
            'message': "Profil yangilandi",
            'user': UserSerializer(request.user).data,
        }, status=status.HTTP_200_OK)