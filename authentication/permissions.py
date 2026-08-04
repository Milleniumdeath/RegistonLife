from rest_framework.permissions import BasePermission
from authentication.models import UserRole

class IsAdminUserRole(BasePermission):
    """Faqat Admin roliga ega bo'lgan foydalanuvchilar uchun"""
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == UserRole.ADMIN)


class IsWorkerUserRole(BasePermission):
    """Faqat Worker yoki Admin roliga ega foydalanuvchilar uchun"""
    def has_permission(self, request, view):
        return bool(
            request.user and request.user.is_authenticated and
            (request.user.role in [UserRole.WORKER, UserRole.ADMIN])
        )


class IsClientUserRole(BasePermission):
    """Faqat oddiy foydalanuvchilar uchun"""
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == UserRole.USER)