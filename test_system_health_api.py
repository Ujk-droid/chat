#!/usr/bin/env python3
"""
Test System Health API Endpoint
"""
import requests

print("Testing /api/system/health endpoint...")
print("="*60)

try:
    response = requests.get("http://127.0.0.1:8000/api/system/health", timeout=5)
    
    print(f"Status Code: {response.status_code}")
    print()
    
    if response.status_code == 200:
        data = response.json()
        print("Response Data:")
        print(f"  CPU Usage: {data.get('cpu_usage_percent', 'N/A')}%")
        print(f"  RAM Usage: {data.get('ram_usage_percent', 'N/A')}%")
        print(f"  RAM: {data.get('ram_used_gb', 'N/A')}GB / {data.get('ram_total_gb', 'N/A')}GB")
        print(f"  Uptime: {data.get('uptime_formatted', 'N/A')}")
        print(f"  AI Agent: {'Running' if data.get('ai_agent_running') else 'Offline'}")
        print(f"  Timestamp: {data.get('timestamp', 'N/A')}")
        print()
        print("[OK] Endpoint is working correctly!")
    else:
        print(f"[ERROR] Unexpected status code: {response.status_code}")
        print(f"Response: {response.text}")
        
except requests.exceptions.ConnectionError:
    print("[ERROR] Connection refused!")
    print()
    print("The server is not running. Start it with:")
    print("  python start_server.py")
except requests.exceptions.Timeout:
    print("[ERROR] Request timed out!")
    print()
    print("The server might be busy or not responding.")
except Exception as e:
    print(f"[ERROR] {e}")

print("="*60)
