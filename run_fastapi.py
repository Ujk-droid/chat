import subprocess
import sys
import os
from pathlib import Path

def install_requirements():
    """Install required packages from requirements.txt"""
    print("Installing requirements...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
    print("Requirements installed successfully!")

def wipe_gmail_session():
    """Check and wipe Gmail session if credentials changed."""
    print("\n" + "=" * 60)
    print("Checking Gmail OAuth session...")
    print("=" * 60)
    
    try:
        # Import and run the wipe function
        from scripts.wipe_gmail_session import wipe_old_session
        needs_fresh_auth = wipe_old_session()
        
        if needs_fresh_auth:
            print("\nFresh OAuth authentication will be required.")
            print("The browser will open when Gmail API is first accessed.\n")
        else:
            print("\nExisting session is valid. Continuing...\n")
    except Exception as e:
        print(f"Note: Could not check Gmail session: {e}")
        print("Authentication will be handled when Gmail API is accessed.\n")

def run_server():
    """Run the FastAPI server"""
    # Wipe old Gmail session if needed before starting
    wipe_gmail_session()
    
    print("Starting FastAPI server on http://127.0.0.1:8000")
    subprocess.check_call([
        sys.executable, "-m", "uvicorn",
        "main_fastapi:app",
        "--host", "127.0.0.1",
        "--port", "8000",
        "--reload"  # Enable auto-reload for development
    ])

if __name__ == "__main__":
    # Install requirements if not already installed
    install_requirements()

    # Run the server
    run_server()