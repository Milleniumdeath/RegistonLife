from django.urls import path
from reports.views import (
    AnalyticsDashboardView,
    DailyReportPreviewView,
    DailyReportExcelView,
    DailyReportPDFView,
)

urlpatterns = [
    path('dashboard/', AnalyticsDashboardView.as_view(), name='analytics_dashboard'),

    # Kunlik hisobot (ishchi/admin)
    path('daily/', DailyReportPreviewView.as_view(), name='daily_report_preview'),
    path('daily/excel/', DailyReportExcelView.as_view(), name='daily_report_excel'),
    path('daily/pdf/', DailyReportPDFView.as_view(), name='daily_report_pdf'),
]
