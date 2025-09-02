from django.contrib import admin
from .models import Voucher, SystemSetting

@admin.register(Voucher)
class VoucherAdmin(admin.ModelAdmin):
    list_display = ('client_name', 'total_ugx', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('client_name', 'phone')

@admin.register(SystemSetting)
class SystemSettingAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False if self.model.objects.count() > 0 else True