#!/usr/bin/env python3
"""
Wipe Gmail Session Script

This script checks if the existing token.json matches the current credentials file.
If the client_id doesn't match, it deletes the token.json to force fresh authentication.

Run this script before starting the server to avoid 'disabled_client' errors.

Usage:
    python scripts/wipe_gmail_session.py
"""

import os
import sys
import json
from pathlib import Path

# Get the base directory (parent of scripts directory)
BASE_DIR = Path(__file__).parent.parent
CREDENTIALS_FILE = BASE_DIR / "crediantial.json"
TOKEN_FILE = BASE_DIR / "token.json"


def get_client_id_from_credentials() -> str:
    """Extract client_id from the credentials file."""
    try:
        with open(CREDENTIALS_FILE, 'r', encoding='utf-8') as f:
            creds_data = json.load(f)
            client_id = creds_data.get('installed', {}).get('client_id')
            if client_id:
                return client_id
            raise ValueError("client_id not found in credentials file")
    except FileNotFoundError:
        raise FileNotFoundError(f"Credentials file not found: {CREDENTIALS_FILE}")
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON in credentials file: {e}")


def get_client_id_from_token() -> str:
    """Extract client_id from the existing token file."""
    try:
        with open(TOKEN_FILE, 'r', encoding='utf-8') as f:
            token_data = json.load(f)
            client_id = token_data.get('client_id')
            if client_id:
                return client_id
            raise ValueError("client_id not found in token file")
    except FileNotFoundError:
        return None
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON in token file: {e}")


def wipe_old_session() -> bool:
    """
    Check if token.json exists and if its client_id matches the credentials file.
    Delete token.json if they don't match to avoid 'disabled_client' errors.
    
    Returns:
        bool: True if token was deleted or didn't exist (fresh auth needed), 
              False if token is valid and matches.
    """
    print("=" * 60)
    print("GMAIL SESSION CHECK")
    print("=" * 60)
    
    # Check if credentials file exists
    if not CREDENTIALS_FILE.exists():
        print(f"ERROR: Credentials file not found: {CREDENTIALS_FILE}")
        print("Please download credentials.json from Google Cloud Console")
        print("and save it as 'crediantial.json' in the zerohakathon directory.")
        return True
    
    # Check if token file exists
    if not TOKEN_FILE.exists():
        print("No existing token file found.")
        print("Fresh OAuth authentication will be required.")
        return True
    
    # Get client IDs
    try:
        expected_client_id = get_client_id_from_credentials()
    except (FileNotFoundError, ValueError) as e:
        print(f"ERROR: {e}")
        return True
    
    try:
        current_client_id = get_client_id_from_token()
    except ValueError as e:
        print(f"WARNING: {e}")
        print("Deleting invalid token file...")
        try:
            TOKEN_FILE.unlink()
            print("Token file deleted.")
        except Exception as delete_err:
            print(f"ERROR deleting token file: {delete_err}")
        return True
    
    # Compare client IDs
    if expected_client_id != current_client_id:
        print("Client ID MISMATCH detected!")
        print(f"  Credentials: {expected_client_id[:50]}...")
        print(f"  Token:       {current_client_id[:50]}...")
        print("\nDeleting old token.json to force fresh authentication...")
        
        try:
            TOKEN_FILE.unlink()
            print("SUCCESS: Old token.json deleted.")
            print("\nWhen you start the server, a browser window will open")
            print("for fresh OAuth2 authentication with the new credentials.")
            return True
        except Exception as e:
            print(f"ERROR deleting token file: {e}")
            print("Please manually delete: {TOKEN_FILE}")
            return True
    
    print("Client ID match confirmed.")
    print(f"  Client ID: {expected_client_id[:50]}...")
    print("\nExisting session is valid. No action needed.")
    return False


def force_wipe() -> bool:
    """Force delete the token file regardless of client_id match."""
    print("=" * 60)
    print("FORCE WIPE GMAIL SESSION")
    print("=" * 60)
    
    if not TOKEN_FILE.exists():
        print("No token file exists. Nothing to delete.")
        return True
    
    try:
        TOKEN_FILE.unlink()
        print(f"SUCCESS: Token file deleted: {TOKEN_FILE}")
        print("\nFresh OAuth authentication will be required on next run.")
        return True
    except Exception as e:
        print(f"ERROR: Failed to delete token file: {e}")
        return False


def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Check and wipe Gmail OAuth session if credentials changed"
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Force delete token.json regardless of client_id match"
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Minimal output (for scripting)"
    )
    
    args = parser.parse_args()
    
    if args.force:
        success = force_wipe()
    else:
        success = wipe_old_session()
    
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
