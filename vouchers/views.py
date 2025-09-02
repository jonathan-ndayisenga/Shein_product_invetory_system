# vouchers/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse
from django.db.models import Sum, Q
from django.db.models.functions import TruncMonth
from django.contrib import messages
from django.views.decorators.http import require_http_methods
from django.template.loader import get_template
from django.contrib.auth.decorators import login_required

from .models import Voucher, SystemSetting
from .forms import VoucherForm, SystemSettingForm
from .utils import generate_pdf, send_whatsapp
from .utils import send_whatsapp_async


from .utils import send_whatsapp_async  # Import the async function

@login_required
def dashboard(request):
    """Main dashboard view with sales overview and recent vouchers"""
    query = request.GET.get('q', '')
    
    # Apply search filter if query exists
    vouchers = Voucher.objects.all()
    if query:
        vouchers = vouchers.filter(
            Q(client_name__icontains=query) |
            Q(phone__icontains=query)
        )
    
    # Get recent vouchers (3 most recent)
    vouchers = vouchers.order_by('-created_at')[:3]

    # Calculate sales metrics
    total_sales = Voucher.objects.aggregate(Sum('total_ugx'))['total_ugx__sum'] or 0
    unpaid = Voucher.objects.filter(status='unpaid').count()
    partial = Voucher.objects.filter(status='partial').count()
    paid = Voucher.objects.filter(status='paid').count()

    # Monthly sales breakdown
    monthly_sales = (
        Voucher.objects
        .annotate(month=TruncMonth('created_at'))
        .values('month')
        .annotate(total=Sum('total_ugx'))
        .order_by('-month')
    )

    return render(request, 'vouchers/dashboard.html', {
        'vouchers': vouchers,
        'total_sales': total_sales,
        'pending': unpaid,
        'partial': partial,
        'completed': paid,
        'monthly_sales': monthly_sales,
        'query': query,
    })

@login_required
def voucher_history(request):
    """View showing all voucher history"""
    all_vouchers = Voucher.objects.order_by('-created_at')
    return render(request, 'vouchers/history.html', {'vouchers': all_vouchers})

@login_required
def voucher_update_form(request, pk):
    """Form for updating voucher status"""
    voucher = get_object_or_404(Voucher, pk=pk)
    form = VoucherForm(instance=voucher)
    return render(request, 'vouchers/partials/update_form.html', {
        'form': form, 
        'voucher': voucher
    })

@login_required
@require_http_methods(["POST"])
def update_voucher(request, pk):
    """Process voucher update form and redirect to dashboard"""
    voucher = get_object_or_404(Voucher, pk=pk)
    form = VoucherForm(request.POST, instance=voucher)
    
    if form.is_valid():
        form.save()
        messages.success(request, 'Voucher updated successfully!')
        return redirect('dashboard')  # Redirect to dashboard after successful update
    
    # If form is invalid, re-render the form with errors
    return render(request, 'vouchers/partials/update_form.html', {
        'form': form,
        'voucher': voucher
    })

@login_required
def create_voucher(request):
    """Create a new voucher with WhatsApp delivery"""
    settings_obj = SystemSetting.load()
    
    if request.method == 'POST':
        form = VoucherForm(request.POST)
        if form.is_valid():
            voucher = form.save(commit=False)
            
            # Apply system settings
            voucher.exchange_rate = settings_obj.exchange_rate
            voucher.tax_percentage = settings_obj.tax_percentage
            
            voucher.save()
            messages.success(request, 'Voucher created successfully!')
            
            # Send WhatsApp notification if phone is provided
            if voucher.phone:
                send_whatsapp_async(
                    phone=voucher.phone,
                    message="Your voucher is being processed...",  # Initial message
                    voucher=voucher  # Pass the voucher object
                )
                messages.info(request, 'WhatsApp notification is being sent in the background')
            
            return redirect('voucher_detail', pk=voucher.pk)
    else:
        form = VoucherForm()

    return render(request, 'vouchers/create_voucher.html', {'form': form})

@login_required
def voucher_detail(request, pk):
    """View voucher details"""
    voucher = get_object_or_404(Voucher, pk=pk)
    return render(request, 'vouchers/voucher_detail.html', {'voucher': voucher})

@login_required
def voucher_pdf(request, pk):
    """Generate PDF for a voucher"""
    voucher = get_object_or_404(Voucher, pk=pk)
    pdf_content = generate_pdf('vouchers/voucher_pdf.html', {'voucher': voucher})

    if pdf_content:
        response = HttpResponse(pdf_content, content_type='application/pdf')
        response['Content-Disposition'] = f'filename="voucher_{voucher.pk}.pdf"'
        return response
    
    return HttpResponse("Error generating PDF", status=500)

@login_required
def system_settings(request):
    """Update system settings"""
    settings_obj = SystemSetting.load()
    
    if request.method == 'POST':
        form = SystemSettingForm(request.POST, instance=settings_obj)
        if form.is_valid():
            form.save()
            messages.success(request, 'Settings updated successfully!')
            return redirect('system_settings')
    else:
        form = SystemSettingForm(instance=settings_obj)
    
    return render(request, 'vouchers/system_settings.html', {'form': form})

@login_required
def search_vouchers(request):
    """Search vouchers by client name"""
    query = request.GET.get('q', '')
    results = Voucher.objects.filter(client_name__icontains=query) if query else []
    return render(request, 'vouchers/search_results.html', {
        'results': results,
        'query': query
    })

@login_required
def process_voucher_creation(voucher_id, message):
    """Helper function to process voucher creation (for async tasks)"""
    voucher = Voucher.objects.get(pk=voucher_id)
    pdf_content = generate_pdf('vouchers/voucher_pdf.html', {'voucher': voucher})

    if voucher.phone:
        send_whatsapp(voucher.phone, message, pdf_content)
        voucher.whatsapp_sent = True
        voucher.save()