from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('create/', views.create_voucher, name='create_voucher'),
    path('voucher/<int:pk>/', views.voucher_detail, name='voucher_detail'),
    path('voucher/<int:pk>/pdf/', views.voucher_pdf, name='voucher_pdf'),
    path('settings/', views.system_settings, name='system_settings'),
    path('search/', views.search_vouchers, name='search_vouchers'),
    
    # Updated paths to match view function names
    path('vouchers/<int:pk>/update/', views.update_voucher, name='voucher_update'),
    path('vouchers/<int:pk>/update-form/', views.voucher_update_form, name='voucher_update_form'),
    path('vouchers/history/', views.voucher_history, name='voucher_history'),
]