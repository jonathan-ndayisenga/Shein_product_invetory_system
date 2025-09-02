# vouchers/utils.py
import threading
import os
import uuid
from django.template.loader import render_to_string
from io import BytesIO
from xhtml2pdf import pisa
from django.conf import settings
from twilio.rest import Client
import boto3
from botocore.exceptions import ClientError

def generate_pdf(template, context):
    """Generate PDF content from HTML template"""
    html = render_to_string(template, context)
    result = BytesIO()
    pdf = pisa.pisaDocument(BytesIO(html.encode("UTF-8")), result)
    if not pdf.err:
        return result.getvalue()
    return None

def upload_to_cloud_storage(pdf_content, filename=None):
    """
    Upload PDF to AWS S3 and return public URL
    Requires boto3 and AWS credentials
    """
    # Generate unique filename if not provided
    if not filename:
        filename = f"vouchers/voucher_{uuid.uuid4().hex}.pdf"
    
    try:
        # Initialize S3 client
        s3 = boto3.client(
            's3',
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.AWS_S3_REGION_NAME
        )
        
        # Upload file to S3
        s3.put_object(
            Bucket=settings.AWS_STORAGE_BUCKET_NAME,
            Key=filename,
            Body=pdf_content,
            ContentType='application/pdf',
            ACL='public-read'  # Make the file publicly accessible
        )
        
        # Generate public URL
        url = f"https://{settings.AWS_STORAGE_BUCKET_NAME}.s3.{settings.AWS_S3_REGION_NAME}.amazonaws.com/{filename}"
        return url
        
    except ClientError as e:
        print(f"Cloud storage error: {e}")
        return None
    except Exception as e:
        print(f"Error uploading to cloud storage: {e}")
        return None

def send_whatsapp(phone, message, pdf_url=None):
    """
    Send WhatsApp message with optional PDF attachment
    """
    try:
        # Initialize Twilio client
        client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
        
        # Prepare message parameters
        message_params = {
            'body': message,
            'from_': f'whatsapp:{settings.WHATSAPP_FROM_NUMBER}',
            'to': f'whatsapp:{phone}'
        }
        
        # Add PDF URL if provided
        if pdf_url:
            message_params['media_url'] = [pdf_url]
        
        # Send message
        message = client.messages.create(**message_params)
        print(f"Sent WhatsApp to {phone}: {message.sid}")
        return True
        
    except Exception as e:
        print(f"WhatsApp error: {e}")
        return False

def send_whatsapp_async(phone, message, voucher):
    """Send WhatsApp with PDF in background thread"""
    def send_task():
        try:
            # Generate PDF
            pdf_content = generate_pdf('vouchers/voucher_pdf.html', {'voucher': voucher})
            if not pdf_content:
                print("PDF generation failed")
                return
            
            # Upload PDF to cloud storage
            filename = f"vouchers/voucher_{voucher.id}.pdf"
            pdf_url = upload_to_cloud_storage(pdf_content, filename)
            
            if not pdf_url:
                print("Cloud storage upload failed")
                return
                
            # Create message content
            full_message = (
                f"Hello {voucher.client_name}!\n"
                f"Your Shein voucher is ready.\n"
                f"Total: ${voucher.total_usd}\n"
                f"Amount: {voucher.total_ugx} UGX\n"
                f"Status: {voucher.get_status_display()}\n"
                f"Download receipt: {pdf_url}"
            )
            
            # Send via WhatsApp
            if send_whatsapp(phone, full_message, pdf_url):
                # Update voucher status
                voucher.whatsapp_sent = True
                voucher.save()
                print(f"WhatsApp sent successfully to {phone}")
                
        except Exception as e:
            print(f"Error in WhatsApp background task: {e}")
    
    # Start the background thread
    thread = threading.Thread(target=send_task)
    thread.daemon = True  # Daemonize thread
    thread.start()
    print(f"Started WhatsApp thread for {phone}")