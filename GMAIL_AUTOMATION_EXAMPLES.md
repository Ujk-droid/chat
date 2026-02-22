"""
Example usage of the new Gmail Automation script
"""

# Example 1: Basic usage
print("# Example 1: Run continuously with default 30-second polling")
print("python gmail_automation.py")
print()

print("# Example 2: Run with custom polling interval (60 seconds)")
print("python gmail_automation.py --interval 60")
print()

print("# Example 3: Run once to process new emails then exit")
print("python gmail_automation.py --once")
print()

print("# Example 4: Run with custom credentials file")
print("python gmail_automation.py --credentials /path/to/my/credentials.json --interval 45")
print()

print("# Example 5: Using the GmailAutomation class programmatically")
print("""
from gmail_automation import GmailAutomation

# Create automation instance with 45-second polling
automation = GmailAutomation(poll_interval=45)

# Connect to Gmail API
automation.connect()

# Process new emails once
count = automation.check_and_process_emails()
print(f"Processed {count} emails")

# Or run continuously
# automation.run()  # This will run until interrupted
""")