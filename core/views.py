from django.conf import settings
from django.shortcuts import render
from pool_config.models import PoolSchedule, ExtraItemCatalog


def _pool_public_context():
    """Landing va bron sahifalari uchun umumiy ochiq ma'lumot (jadval va buyumlar)."""
    return {
        'schedules': PoolSchedule.objects.filter(is_open=True).order_by('day_of_week'),
        'extra_items': ExtraItemCatalog.objects.filter(is_active=True),
        'google_client_id': settings.GOOGLE_OAUTH_CLIENT_ID,
    }


def landing_page(request):
    return render(request, 'landing/index.html', _pool_public_context())


def booking_page(request):
    """Mijozlar uchun alohida bron qilish sahifasi."""
    return render(request, 'user/booking.html', _pool_public_context())