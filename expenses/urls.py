from django.urls import path
from expenses.views import CreateExpenseView

urlpatterns = [
    path('create/', CreateExpenseView.as_view(), name='create_expense'),
]