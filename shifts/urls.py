from django.urls import path
from shifts.views import ActiveShiftView, StartShiftView, CloseShiftView

urlpatterns = [
    path('active/', ActiveShiftView.as_view(), name='active_shift'),
    path('start/', StartShiftView.as_view(), name='start_shift'),
    path('<uuid:shift_id>/close/', CloseShiftView.as_view(), name='close_shift'),
]