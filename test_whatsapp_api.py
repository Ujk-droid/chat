#!/usr/bin/env python3
"""
Test the WhatsApp API endpoint
"""
import requests
import json

# Test the WhatsApp list endpoint
response = requests.get("http://127.0.0.1:8000/api/whatsapp/list")

print(f"Status Code: {response.status_code}")
print()

if response.status_code == 200:
    data = response.json()
    messages = data.get('messages', [])
    
    print(f"Found {len(messages)} WhatsApp message(s):")
    print("="*60)
    
    for msg in messages:
        print(f"ID: {msg.get('id', 'N/A')}")
        print(f"From: {msg.get('sender', 'N/A')}")
        print(f"Content: {msg.get('content', 'N/A')}")
        print(f"Time: {msg.get('timeAgo', 'N/A')}")
        print(f"Direction: {msg.get('direction', 'N/A')}")
        print("-"*60)
else:
    print(f"Error: {response.text}")
