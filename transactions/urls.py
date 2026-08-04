from django.urls import path
from transactions.views import CreateOtherIncomeView, IncomeJournalView

urlpatterns = [
    path('other-income/', CreateOtherIncomeView.as_view(), name='create_other_income'),
    path('journal/', IncomeJournalView.as_view(), name='income_journal'),
]
