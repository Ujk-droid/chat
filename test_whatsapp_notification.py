#!/usr/bin/env python3
"""
Test WhatsApp Notification - System Fully Operational
"""
import os
from dotenv import load_dotenv
from twilio.rest import Client

load_dotenv()

# Twilio Configuration - Explicit WhatsApp formatting
TWILIO_SID = os.getenv('TWILIO_ACCOUNT_SID')
TWILIO_TOKEN = os.getenv('TWILIO_AUTH_TOKEN')
TWILIO_WHATSAPP_NUMBER = os.getenv('TWILIO_WHATSAPP_NUMBER', '+14155238886')
CEO_PHONE_NUMBER = os.getenv('CEO_PHONE_NUMBER', '+923298388739')

# Ensure numbers are formatted correctly (remove any existing 'whatsapp:' prefix)
def format_whatsapp_number(number):
    """Ensure number is formatted as whatsapp:+number"""
    clean_number = number.replace('whatsapp:', '')
    return f"whatsapp:{clean_number}"

FROM_WHATSAPP = format_whatsapp_number(TWILIO_WHATSAPP_NUMBER)
TO_WHATSAPP = format_whatsapp_number(CEO_PHONE_NUMBER)

print("="*60)
print("WHATSAPP NOTIFICATION TEST")
print("="*60)
print(f"From: {FROM_WHATSAPP}")
print(f"To: {TO_WHATSAPP}")
print("="*60)

# Initialize Twilio client
try:
    twilio_client = Client(TWILIO_SID, TWILIO_TOKEN)
    print("Twilio client initialized successfully")
except Exception as e:
    print(f"Error initializing Twilio client: {e}")
    exit(1)

# Test message (ASCII only to avoid Windows console encoding issues)
test_message = "AI Agent System is now Fully Operational and Integrated with LinkedIn, Odoo, and Gmail!"

print()
print(f"Sending message: {test_message}")
print()

try:
    # Send WhatsApp message
    message = twilio_client.messages.create(
        body=test_message,
        from_=FROM_WHATSAPP,
        to=TO_WHATSAPP
    )
    
    print("="*60)
    print("[SUCCESS]")
    print("="*60)
    print(f"Message SID: {message.sid}")
    print(f"Status: {message.status}")
    print(f"From: {message.from_}")
    print(f"To: {message.to}")
    print("="*60)
    print()
    print("[OK] WhatsApp notification sent successfully!")
    print()
    
except Exception as e:
    print("="*60)
    print("[ERROR]")
    print("="*60)
    print(f"Error: {e}")
    print()
    print("Troubleshooting tips:")
    print("1. Check if Twilio Sandbox is active")
    print("2. Verify phone numbers are in E.164 format")
    print("3. Ensure WhatsApp numbers are verified in Twilio")
    print("4. Check Twilio account SID and auth token")
