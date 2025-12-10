from django.urls import path
from . import views

urlpatterns = [
    path('', views.student_login, name='student_login'),
    path('logout/', views.student_logout, name='student_logout'),

    path('dashboard/', views.student_dashboard, name='student_dashboard'),

    # Results – exam-specific
    path('view-result/<int:exam_id>/', views.view_result, name='view_result'),
    path('download-result/<int:exam_id>/', views.download_result, name='download_result'),

    # Halltickets – exam-specific
    path('download-hallticket/<int:exam_id>/', views.download_hallticket, name='download_hallticket'),
    path('download-hallticket-pdf/<int:exam_id>/', views.generate_hallticket_pdf, name='download_hallticket_pdf'),

    # Legacy bulk upload endpoints (still usable if needed)
    path('bulk-upload-results/', views.bulk_upload_results, name='bulk_upload_results'),
    path('bulk-upload-halltickets/', views.bulk_upload_halltickets, name='bulk_upload_halltickets'),
]
