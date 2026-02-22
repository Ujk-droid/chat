#!/usr/bin/env python3
"""
Gmail Connection Diagnostic Tool
===============================

This script diagnoses Gmail connection issues by testing various connection methods
and checking credential validity.
"""

import os
import pickle
import json
from datetime import datetime, timedelta
from pathlib import Path
from dotenv import load_dotenv
from google.oauth2.credentials import Credentials

# Load environment variables
load_dotenv()

def check_gmail_env_vars():
    """Check if Gmail environment variables are properly set."""
    print("Checking Gmail environment variables...")
    
    required_vars = {
        'GMAIL_USER': os.getenv("GMAIL_USER"),
        'GMAIL_PASS': os.getenv("GMAIL_PASS"),
        'GMAIL_CLIENT_ID': os.getenv("GMAIL_CLIENT_ID"),
        'GMAIL_CLIENT_SECRET': os.getenv("GMAIL_CLIENT_SECRET")
    }
    
    all_set = True
    for var, value in required_vars.items():
        status = "[OK]" if value else "[ERR]"
        print(f"  {status} {var}: {'SET' if value else 'NOT SET'}")
        if not value:
            all_set = False
    
    return all_set

def check_credential_files():
    """Check if credential files exist and are valid."""
    print("\nChecking credential files...")
    
    credentials_json_path = Path(__file__).parent / "credentials.json"
    token_pickle_path = Path(__file__).parent / "token.pickle"
    
    files_status = {
        'credentials.json': credentials_json_path.exists(),
        'token.pickle': token_pickle_path.exists()
    }
    
    for file, exists in files_status.items():
        status = "[OK]" if exists else "[ERR]"
        print(f"  {status} {file}: {'EXISTS' if exists else 'MISSING'}")
    
    # Check if credentials.json is valid JSON
    if files_status['credentials.json']:
        try:
            with open(credentials_json_path, 'r') as f:
                creds_data = json.load(f)
            print("  [OK] credentials.json: VALID JSON")
            
            # Check for required fields in credentials.json
            required_fields = ['client_id', 'client_secret', 'project_id']
            missing_fields = []
            if isinstance(creds_data, dict) and 'installed' in creds_data:
                creds_data = creds_data['installed']
            
            for field in required_fields:
                if field not in creds_data:
                    missing_fields.append(field)
            
            if missing_fields:
                print(f"  [WARN] Missing fields in credentials.json: {missing_fields}")
            else:
                print("  [OK] credentials.json: Contains required fields")
                
        except json.JSONDecodeError:
            print("  [ERR] credentials.json: INVALID JSON FORMAT")
        except Exception as e:
            print(f"  [ERR] credentials.json: Error reading - {e}")
    
    # Check if token.pickle is valid
    if files_status['token.pickle']:
        try:
            with open(token_pickle_path, 'rb') as f:
                token_data = pickle.load(f)
            
            if isinstance(token_data, Credentials):
                print("  [OK] token.pickle: VALID CREDENTIALS OBJECT")
                
                # Check if token is expired
                if token_data.expired:
                    print("  [WARN] token.pickle: TOKEN IS EXPIRED")
                    return True, True, True  # Files exist but token is expired
                else:
                    print("  [OK] token.pickle: TOKEN IS VALID AND NOT EXPIRED")
                    return True, True, False  # Files exist and token is valid
            else:
                print("  [ERR] token.pickle: INVALID CREDENTIALS FORMAT")
                return True, True, False  # Files exist but invalid format
        except Exception as e:
            print(f"  [ERR] token.pickle: Error reading - {e}")
            return files_status['credentials.json'], False, False  # credentials.json exists, token.pickle has issues
    
    return files_status['credentials.json'], files_status['token.pickle'], False

def test_gmail_api_connection():
    """Test Gmail API connection."""
    print("\nTesting Gmail API connection...")
    
    try:
        from google.auth.transport.requests import Request
        from google_auth_oauthlib.flow import InstalledAppFlow
        from googleapiclient.discovery import build
        
        # Check if credential files exist
        credentials_json_path = Path(__file__).parent / "credentials.json"
        token_pickle_path = Path(__file__).parent / "token.pickle"
        
        if not token_pickle_path.exists():
            print("  [ERR] No token.pickle file found. Need to authenticate first.")
            print("  Please run the Gmail watcher once to generate the token.")
            return False
        
        # Load credentials
        creds = None
        if token_pickle_path.exists():
            with open(token_pickle_path, 'rb') as f:
                creds = pickle.load(f)
        
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                print("  [INFO] Token expired but has refresh token, attempting refresh...")
                try:
                    creds.refresh(Request())
                    print("  [OK] Token refreshed successfully")
                    # Save the refreshed token
                    with open(token_pickle_path, 'wb') as f:
                        pickle.dump(creds, f)
                    print("  [OK] Refreshed token saved")
                except Exception as e:
                    print(f"  [ERR] Failed to refresh token: {e}")
                    print("  [INFO] You need to re-authenticate. Run the Gmail watcher to get a new token.")
                    return False
            else:
                print("  [ERR] No valid credentials available.")
                print("  [INFO] Run the Gmail watcher to authenticate.")
                return False
        
        # Try to build the service
        service = build('gmail', 'v1', credentials=creds)
        
        # Test with a simple API call
        profile = service.users().getProfile(userId='me').execute()
        print(f"  [OK] Successfully connected to Gmail API as: {profile.get('emailAddress', 'Unknown')}")
        
        return True
        
    except ImportError as e:
        print(f"  [ERR] Missing required packages: {e}")
        print("  [INFO] Install required packages: pip install google-api-python-client google-auth-httplib2 google-auth-oauthlib")
        return False
    except Exception as e:
        print(f"  [ERR] Gmail API connection failed: {e}")
        return False

def test_imap_connection():
    """Test IMAP connection."""
    print("\nTesting IMAP connection...")
    
    gmail_user = os.getenv("GMAIL_USER")
    gmail_pass = os.getenv("GMAIL_PASS")
    
    if not gmail_user or not gmail_pass:
        print("  [ERR] GMAIL_USER or GMAIL_PASS not set in .env")
        return False
    
    try:
        import imaplib
        
        # Connect to Gmail IMAP server
        mail = imaplib.IMAP4_SSL("imap.gmail.com")
        mail.login(gmail_user, gmail_pass)
        
        # Check mailbox status
        status, messages = mail.select("inbox")
        if status == "OK":
            print(f"  [OK] Successfully connected to Gmail IMAP as: {gmail_user}")
            # Get message count
            email_ids = messages[0].split()
            print(f"  [INFO] Inbox has {len(email_ids)} messages")
        else:
            print(f"  [WARN] Could connect but couldn't select inbox: {status}")
        
        mail.close()
        mail.logout()
        return True
        
    except ImportError:
        print("  [ERR] imaplib not available (should be part of standard library)")
        return False
    except Exception as e:
        print(f"  [ERR] IMAP connection failed: {e}")
        print("  [INFO] This could be due to incorrect credentials or 2-factor authentication.")
        print("  [INFO] For Gmail, you may need to use an App Password instead of your regular password.")
        return False

def suggest_fixes():
    """Suggest fixes for Gmail connection issues."""
    print("\n" + "="*60)
    print("SUGGESTED FIXES:")
    print("="*60)
    print("1. For Gmail API (OAuth) issues:")
    print("   - Ensure 'credentials.json' contains valid OAuth 2.0 credentials")
    print("   - Enable Gmail API in Google Cloud Console")
    print("   - If token is expired, delete 'token.pickle' and run the watcher again")
    print("   - Make sure the correct scopes are enabled in your Google Cloud project")
    print("")
    print("2. For IMAP issues:")
    print("   - Enable 2-factor authentication on your Google account")
    print("   - Generate an App Password for the application")
    print("   - Use the App Password instead of your regular password")
    print("   - Check if IMAP is enabled in Gmail settings")
    print("")
    print("3. Required scopes for Digital FTE:")
    print("   - https://www.googleapis.com/auth/gmail.readonly (for reading)")
    print("   - https://www.googleapis.com/auth/gmail.modify (for modifying labels)")
    print("   - https://www.googleapis.com/auth/gmail.compose (for sending)")

def main():
    """Main diagnostic function."""
    print("Gmail Connection Diagnostic Tool")
    print("="*50)
    
    # Check environment variables
    env_ok = check_gmail_env_vars()
    
    # Check credential files
    creds_exist, token_valid, token_expired = check_credential_files()
    
    # Test Gmail API connection
    api_ok = test_gmail_api_connection()
    
    # Test IMAP connection
    imap_ok = test_imap_connection()
    
    print("\n" + "="*50)
    print("DIAGNOSIS RESULTS:")
    print("="*50)
    print(f"Gmail Environment Variables: {'[OK]' if env_ok else '[ERR]'}")
    print(f"Credential Files: {'[OK]' if creds_exist else '[ERR]'}")
    print(f"Token Status: {'[EXPIRED]' if token_expired else '[VALID]' if token_valid else '[INVALID]'}")
    print(f"Gmail API Connection: {'[OK]' if api_ok else '[ERR]'}")
    print(f"IMAP Connection: {'[OK]' if imap_ok else '[ERR]'}")
    
    if api_ok or imap_ok:
        print("\n[OK] At least one Gmail connection method is working!")
    else:
        print("\n[ERR] Both Gmail connection methods are failing.")
        suggest_fixes()
    
    print(f"\nFor OAuth re-authentication, run: python gmail_watcher.py --once")

if __name__ == "__main__":
    main()