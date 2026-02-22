"""
Full-Time Employee Mode Orchestrator
====================================

This script implements the Full-Time Employee mode with the following tasks:
1. Odoo to Social Media: Fetch latest products from Odoo and generate LinkedIn posts
2. Financial Audit: Scan unpaid invoices and generate risk client summary
3. Autonomous Loop: Check for approved files and post them to social media
4. CEO Alert: Check for overdue invoices (>30 days) and send WhatsApp alerts
"""

import os
import sys
import time
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add the project root to the path so we can import modules
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Import the skills
from skills.odoo_social_media import generate_linkedin_posts_for_products
from skills.financial_audit import generate_risk_client_summary
from skills.autonomous_loop import check_approved_and_post
from skills.ceo_alert import check_overdue_invoices_and_alert


def run_full_time_employee_mode():
    """
    Runs the Full-Time Employee mode with all four tasks.
    """
    print("="*60)
    print("[RUNNING] STARTING FULL-TIME EMPLOYEE MODE")
    print("="*60)
    print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    # Task 1: Odoo to Social Media
    print("[TASK 1] Odoo to Social Media")
    print("- Fetching latest products from Odoo and generating LinkedIn posts...")
    try:
        success = generate_linkedin_posts_for_products()
        if success:
            print("[SUCCESS] LinkedIn posts generated successfully!")
        else:
            print("[ERROR] Failed to generate LinkedIn posts")
    except Exception as e:
        print(f"[ERROR] Error in Task 1 (Odoo to Social Media): {e}")
    print()
    
    # Task 2: Financial Audit
    print("[TASK 2] Financial Audit")
    print("- Scanning unpaid invoices and generating risk client summary...")
    try:
        success = generate_risk_client_summary()
        if success:
            print("[SUCCESS] Financial audit completed successfully!")
        else:
            print("[ERROR] Failed financial audit")
    except Exception as e:
        print(f"[ERROR] Error in Task 2 (Financial Audit): {e}")
    print()
    
    # Task 3: Autonomous Loop
    print("[TASK 3] Autonomous Loop")
    print("- Checking for approved files and posting to social media...")
    try:
        success = check_approved_and_post()
        if success:
            print("[SUCCESS] Autonomous loop completed successfully!")
        else:
            print("[ERROR] Failed autonomous loop")
    except Exception as e:
        print(f"[ERROR] Error in Task 3 (Autonomous Loop): {e}")
    print()
    
    # Task 4: CEO Alert
    print("[TASK 4] CEO Alert")
    print("- Checking for overdue invoices and sending alerts...")
    try:
        success = check_overdue_invoices_and_alert()
        if success:
            print("[SUCCESS] CEO alert check completed successfully!")
        else:
            print("[ERROR] Failed CEO alert check")
    except Exception as e:
        print(f"[ERROR] Error in Task 4 (CEO Alert): {e}")
    print()
    
    print("="*60)
    print("[COMPLETED] FULL-TIME EMPLOYEE MODE COMPLETED")
    print(f"Finished at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*60)


def run_continuous_mode(interval_minutes=60):
    """
    Runs the Full-Time Employee mode continuously at specified intervals.
    
    Args:
        interval_minutes: How often to run the tasks (in minutes)
    """
    print(f"🔄 Starting Continuous Full-Time Employee Mode (every {interval_minutes} minutes)")
    print("Press Ctrl+C to stop")
    
    try:
        while True:
            run_full_time_employee_mode()
            print(f"\n⏳ Waiting {interval_minutes} minutes until next cycle...")
            time.sleep(interval_minutes * 60)
    except KeyboardInterrupt:
        print("\n🛑 Continuous mode stopped by user.")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Full-Time Employee Mode Orchestrator")
    parser.add_argument("--continuous", "-c", action="store_true", 
                        help="Run in continuous mode with specified interval")
    parser.add_argument("--interval", "-i", type=int, default=60,
                        help="Interval in minutes for continuous mode (default: 60)")
    
    args = parser.parse_args()
    
    if args.continuous:
        run_continuous_mode(args.interval)
    else:
        run_full_time_employee_mode()