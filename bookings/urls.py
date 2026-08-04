from django.urls import path
from bookings.views import (
    UserBookingListCreateView,
    UploadReceiptView,
    WorkerPendingBookingsView,
    ReviewBookingView,
    PricingRuleView,
    PricingRuleDetailView,
)

urlpatterns = [
    # Client endpoints
    path('my-bookings/', UserBookingListCreateView.as_view(), name='my_bookings'),
    path('<uuid:booking_id>/upload-receipt/', UploadReceiptView.as_view(), name='upload_receipt'),

    # Worker / Admin endpoints
    path('worker/pending/', WorkerPendingBookingsView.as_view(), name='worker_pending_bookings'),
    path('worker/<uuid:booking_id>/review/', ReviewBookingView.as_view(), name='review_booking'),

    # Narx qoidalari (admin)
    path('pricing/', PricingRuleView.as_view(), name='pricing_rules'),
    path('pricing/<int:rule_id>/', PricingRuleDetailView.as_view(), name='pricing_rule_detail'),
]