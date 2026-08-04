from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import TemplateView
from core.views import landing_page, booking_page
from bookings.views import WorkerDashboardView

urlpatterns = [
    # Bo'sh yo'nalish = Landing Page (jadval va narxlar bilan)
    path('', landing_page, name='landing_page'),
    # Mijozlar uchun alohida bron qilish sahifasi
    path('bron/', booking_page, name='booking_page'),

    # --- PWA (telefon/ish stoliga o'rnatiladigan ilova) ---
    # Ikkalasi ham ildizdan beriladi: service worker butun saytni qamrashi uchun
    # uning manzili '/sw.js' bo'lishi shart (scope = '/').
    path('manifest.json', TemplateView.as_view(
        template_name='pwa/manifest.json',
        content_type='application/manifest+json'), name='pwa_manifest'),
    path('sw.js', TemplateView.as_view(
        template_name='pwa/sw.js',
        content_type='application/javascript'), name='pwa_sw'),
    path('worker/dashboard/', WorkerDashboardView.as_view(), name='worker_dashboard'),
    path('worker/cashier/', TemplateView.as_view(template_name='worker/cashier.html'), name='worker_cashier'),
    path('worker/reports/', TemplateView.as_view(template_name='worker/reports.html'), name='worker_reports'),
    path('worker/settings/', TemplateView.as_view(template_name='worker/settings.html'), name='worker_settings'),
    path('profile/', TemplateView.as_view(template_name='user/profile.html'), name='user_profile_page'),
    path('manage/', TemplateView.as_view(template_name='admin/dashboard.html'), name='admin_dashboard'),
    path('admin/', admin.site.urls),
    path('api/auth/', include('authentication.urls')),
    path('api/pool/', include('pool_config.urls')),
    path('api/bookings/', include('bookings.urls')),
    path('api/shifts/', include('shifts.urls')),
    path('api/visits/', include('visits.urls')),
    path('api/expenses/', include('expenses.urls')),
    path('api/transactions/', include('transactions.urls')),
    path('api/reports/', include('reports.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
elif settings.SERVE_MEDIA_FILES:
    # Prod'da /media/ ni odatda hosting o'zi beradi (PythonAnywhere: Web tab →
    # Static files → URL '/media/', Directory '<loyiha>/media'). Agar shu
    # sozlama qilinmagan bo'lsa, .env da DJANGO_SERVE_MEDIA=True qo'yib,
    # to'lov cheklarini Django'ning o'zi orqali ko'rsatish mumkin — sekinroq,
    # lekin sinov (test) uchun yetarli.
    #
    # Eslatma: /media/ ostidagi fayllar havolani bilgan har kimga ochiq bo'ladi
    # (bu ikkala usulda ham bir xil).
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)