from django.urls import path
from pool_config.views import (
    PoolScheduleManageView, AvailableSlotsView, ExtraItemCatalogView, PaymentSettingsView,
)

urlpatterns = [
    path('schedule/manage/', PoolScheduleManageView.as_view(), name='schedule_manage'),
    path('slots/', AvailableSlotsView.as_view(), name='available_slots'),
    path('extra-items/', ExtraItemCatalogView.as_view(), name='extra_items'),
    path('payment-settings/', PaymentSettingsView.as_view(), name='payment_settings'),
]