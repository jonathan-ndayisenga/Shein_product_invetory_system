# vouchers/forms.py
from django import forms
from .models import Voucher, SystemSetting

class SystemSettingForm(forms.ModelForm):
    class Meta:
        model = SystemSetting
        fields = ['exchange_rate', 'tax_percentage']

class VoucherForm(forms.ModelForm):
    class Meta:
        model = Voucher
        fields = ['client_name', 'phone', 'total_usd', 'status', 'amount_paid']
        widgets = {
            'status': forms.RadioSelect,
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['phone'].required = False
        self.fields['amount_paid'].required = False
        self.fields['total_usd'].widget.attrs.update({'step': '0.01'})
        
        # Remove Shein link field
        self.fields.pop('shein_link', None)