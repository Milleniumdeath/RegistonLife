from django.conf import settings


def google_client_id(request):
    """Google OAuth Client ID va DEBUG bayrog'ini template'larga uzatadi."""
    return {
        'google_client_id': settings.GOOGLE_OAUTH_CLIENT_ID,
        'is_debug': settings.DEBUG,
    }
