# vouchers/models.py
from django.db import models

class SystemSetting(models.Model):
    exchange_rate = models.PositiveIntegerField(default=3700)
    tax_percentage = models.DecimalField(max_digits=4, decimal_places=2, default=10.00)

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

class Voucher(models.Model):
    STATUS_CHOICES = (
        ('unpaid', 'Unpaid'),
        ('partial', 'Partial Payment'),
        ('paid', 'Fully Paid'),
    )

    client_name = models.CharField(max_length=100)
    phone = models.CharField(max_length=20, blank=True, null=True)
    total_usd = models.DecimalField(max_digits=10, decimal_places=2)
    exchange_rate = models.PositiveIntegerField()
    tax_percentage = models.DecimalField(max_digits=4, decimal_places=2)
    total_ugx = models.PositiveIntegerField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='unpaid')
    amount_paid = models.PositiveIntegerField(default=0)
    balance = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    whatsapp_sent = models.BooleanField(default=False)
    shein_cart_link = models.URLField(blank=True, null=True)

    def get_status_color(self):
        return {
            'unpaid': 'red',
            'partial': 'orange',
            'paid': 'green'
        }.get(self.status, 'gray')

    def save(self, *args, **kwargs):
        settings_obj = SystemSetting.load()

        if not self.exchange_rate:
            self.exchange_rate = settings_obj.exchange_rate
        if not self.tax_percentage:
            self.tax_percentage = settings_obj.tax_percentage

        base_amount = float(self.total_usd) * self.exchange_rate
        tax_amount = base_amount * (float(self.tax_percentage) / 100)
        self.total_ugx = int(base_amount + tax_amount)

        if self.status == 'paid':
            self.amount_paid = self.total_ugx

        self.balance = self.total_ugx - self.amount_paid

        super().save(*args, **kwargs)
