from django.urls import path, re_path
from rest_framework_simplejwt.views import TokenRefreshView
from authentication.views import (
    GoogleLoginView, GoogleRedirectCallbackView, AcceptTermsView, UserProfileView,
    AdminWorkerManageView, AdminWorkerFireView, AdminCustomerListView,
)

urlpatterns = [
    path('google/', GoogleLoginView.as_view(), name='google_login'),

    # Google redirect oqimi (iOS PWA uchun). Rejim manzilda beriladi —
    # Google "Authorized redirect URIs" ni aniq mos kelishini talab qiladi.
    re_path(r'^google/callback/(?P<mode>login|register)/$',
            GoogleRedirectCallbackView.as_view(), name='google_redirect_callback'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('accept-terms/', AcceptTermsView.as_view(), name='accept_terms'),
    path('me/', UserProfileView.as_view(), name='user_profile'),

    # Admin — ishchi va mijozlarni boshqarish
    path('admin/workers/', AdminWorkerManageView.as_view(), name='admin_workers'),
    path('admin/workers/<uuid:worker_id>/fire/', AdminWorkerFireView.as_view(), name='admin_worker_fire'),
    path('admin/customers/', AdminCustomerListView.as_view(), name='admin_customers'),
]