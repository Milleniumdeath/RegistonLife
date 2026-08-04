from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.utils import timezone

User = get_user_model()

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'phone_number', 'role', 'avatar_url', 'terms_accepted_at']
        read_only_fields = ['id', 'role', 'terms_accepted_at']


class AdminUserSerializer(serializers.ModelSerializer):
    """Admin panel uchun: ishchi/mijozlar ro'yxatida ko'rsatiladigan maydonlar."""
    full_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ['id', 'full_name', 'username', 'email', 'phone_number',
                  'role', 'avatar_url', 'date_joined']

    def get_full_name(self, obj):
        name = f"{obj.first_name or ''} {obj.last_name or ''}".strip()
        return name or obj.username


class GoogleAuthSerializer(serializers.Serializer):
    id_token = serializers.CharField(required=True, help_text="Google OAuth2 tomonidan berilgan ID Token")


class AcceptTermsSerializer(serializers.Serializer):
    phone_number = serializers.CharField(required=True, max_length=20, help_text="Format: +998901234567")

    def update(self, instance, validated_data):
        instance.phone_number = validated_data.get('phone_number', instance.phone_number)
        instance.terms_accepted_at = timezone.now()
        instance.save()
        return instance