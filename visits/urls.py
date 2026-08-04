from django.urls import path
from visits.views import CreateVisitView

urlpatterns = [
    path('create/', CreateVisitView.as_view(), name='create_visit'),
]