#!/usr/bin/env python3
"""
Orchestrator - The Active Brain (Ralph Wiggum Loop)
====================================================

This orchestrator monitors the vault/Needs_Action folder for new .md files,
triggers Claude CLI to process them, and implements the Ralph Wiggum Loop
for continuous task completion.

Features:
1. Monitors vault/Needs_Action for new .md files
2. Triggers Claude CLI with specific instructions
3. Implements Ralph Wiggum Loop for task persistence
4. Handles retries and error management
5. Logs all events for monitoring
"""

import os
import sys
import time
import logging
import subprocess
import shutil
import schedule
from pathlib import Path
from datetime import datetime
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler


# Configuration
VAULT_DIR = Path(__file__).parent / "vault"
NEEDS_ACTION_DIR = VAULT_DIR / "Needs_Action"
IN_PROGRESS_DIR = VAULT_DIR / "In_Progress"
DONE_DIR = VAULT_DIR / "Done"
PENDING_APPROVAL_DIR = VAULT_DIR / "Pending_Approval"
SOCIAL_PENDING_DIR = VAULT_DIR / "Pending_Approval" / "Social"
APPROVED_DIR = VAULT_DIR / "Approved"
LOGS_DIR = VAULT_DIR / "Logs"

# Ensure directories exist
for dir_path in [NEEDS_ACTION_DIR, IN_PROGRESS_DIR, DONE_DIR, PENDING_APPROVAL_DIR, SOCIAL_PENDING_DIR, APPROVED_DIR, LOGS_DIR]:
    dir_path.mkdir(parents=True, exist_ok=True)

# Setup logging
def setup_logging():
    """Configure logging for the orchestrator."""
    log_file = LOGS_DIR / "orchestrator.log"
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s | %(levelname)-8s | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S',
        handlers=[
            logging.FileHandler(log_file, encoding='utf-8'),
            logging.StreamHandler(sys.stdout)
        ]
    )
    
    return logging.getLogger("orchestrator")


class RalphWiggumLoop:
    """Implements the Ralph Wiggum Loop for persistent task completion."""
    
    def __init__(self, max_retries=3):
        self.max_retries = max_retries
        self.logger = logging.getLogger("orchestrator")
        
    def trigger_claude(self, file_path: Path) -> bool:
        """Trigger Claude CLI to process the file."""
        try:
            # Create the Claude prompt
            prompt = f'Analyze the new file in vault/Needs_Action. Follow Company_Handbook rules. Perform necessary MCP actions (Email/Browser/Social). Move the completed task to vault/Done.'
            
            # Run Claude CLI command
            cmd = ["claude", "computer", "--message", prompt]
            result = subprocess.run(
                cmd,
                cwd=Path(__file__).parent,
                capture_output=True,
                text=True,
                timeout=300  # 5 minute timeout
            )
            
            if result.returncode == 0:
                self.logger.info(f"Successfully triggered Claude for: {file_path.name}")
                return True
            else:
                self.logger.error(f"Claude failed for {file_path.name}: {result.stderr}")
                return False
                
        except subprocess.TimeoutExpired:
            self.logger.error(f"Claude timeout for {file_path.name}")
            return False
        except FileNotFoundError:
            self.logger.error("Claude CLI not found. Please ensure 'claude' is in your PATH.")
            return False
        except Exception as e:
            self.logger.error(f"Error triggering Claude for {file_path.name}: {e}")
            return False
    
    def check_file_exists(self, file_path: Path) -> bool:
        """Check if the file still exists in Needs_Action or In_Progress."""
        # Check in Needs_Action
        needs_action_file = NEEDS_ACTION_DIR / file_path.name
        if needs_action_file.exists():
            return True
            
        # Check in In_Progress
        in_progress_file = IN_PROGRESS_DIR / file_path.name
        if in_progress_file.exists():
            return True
            
        return False
    
    def execute_loop(self, file_path: Path) -> bool:
        """Execute the Ralph Wiggum Loop for a file."""
        self.logger.info(f"Starting Ralph Wiggum Loop for: {file_path.name}")
        
        for attempt in range(1, self.max_retries + 1):
            self.logger.info(f"Attempt {attempt}/{self.max_retries} for: {file_path.name}")
            
            # Trigger Claude
            success = self.trigger_claude(file_path)
            
            if not success:
                self.logger.warning(f"Attempt {attempt} failed for: {file_path.name}")
                
                if attempt >= self.max_retries:
                    # Move to Pending Approval after max retries
                    self.move_to_pending_approval(file_path, f"Failed after {self.max_retries} attempts")
                    return False
                else:
                    # Wait before retry
                    time.sleep(5)
                    continue
            
            # Check if file still exists (meaning task isn't complete)
            if self.check_file_exists(file_path):
                self.logger.info(f"Task not finished, file still exists: {file_path.name}")
                
                # Re-trigger Claude with continuation instruction
                if self.continue_task(file_path):
                    if attempt >= self.max_retries:
                        self.move_to_pending_approval(file_path, f"Still incomplete after {self.max_retries} attempts")
                        return False
                else:
                    if attempt >= self.max_retries:
                        self.move_to_pending_approval(file_path, f"Failed to continue after {self.max_retries} attempts")
                        return False
            else:
                # Task completed successfully
                self.logger.info(f"Task completed successfully: {file_path.name}")
                return True
        
        # If we get here, max retries were reached
        self.move_to_pending_approval(file_path, f"Max retries reached ({self.max_retries})")
        return False
    
    def continue_task(self, file_path: Path) -> bool:
        """Continue the task by re-triggering Claude."""
        try:
            # Create continuation prompt
            prompt = f"Task not finished. Continue working until the file is moved to /Done."
            
            # Run Claude CLI command
            cmd = ["claude", "computer", "--message", prompt]
            result = subprocess.run(
                cmd,
                cwd=Path(__file__).parent,
                capture_output=True,
                text=True,
                timeout=300  # 5 minute timeout
            )
            
            if result.returncode == 0:
                self.logger.info(f"Continuation triggered for: {file_path.name}")
                return True
            else:
                self.logger.error(f"Continuation failed for {file_path.name}: {result.stderr}")
                return False
                
        except subprocess.TimeoutExpired:
            self.logger.error(f"Continuation timeout for {file_path.name}")
            return False
        except Exception as e:
            self.logger.error(f"Error continuing task for {file_path.name}: {e}")
            return False
    
    def move_to_pending_approval(self, file_path: Path, error_note: str):
        """Move the file to Pending Approval with an error note."""
        try:
            # Read the original file content
            original_file = NEEDS_ACTION_DIR / file_path.name
            if not original_file.exists():
                original_file = IN_PROGRESS_DIR / file_path.name
            
            if original_file.exists():
                content = original_file.read_text(encoding='utf-8')
                
                # Add error note to the content
                error_section = f"\n\n## Error Note\n{error_note}\nProcessed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
                updated_content = content + error_section
                
                # Create new file in Pending Approval
                pending_file = PENDING_APPROVAL_DIR / file_path.name
                with open(pending_file, 'w', encoding='utf-8') as f:
                    f.write(updated_content)
                
                # Remove the original file
                original_file.unlink()
                
                self.logger.info(f"Moved {file_path.name} to Pending Approval due to: {error_note}")
            else:
                self.logger.error(f"Original file not found: {file_path.name}")
                
        except Exception as e:
            self.logger.error(f"Error moving {file_path.name} to Pending Approval: {e}")


class OrchestratorHandler(FileSystemEventHandler):
    """Handles file system events for the orchestrator."""
    
    def __init__(self):
        self.ralph_loop = RalphWiggumLoop()
        self.logger = logging.getLogger("orchestrator")
        self.processed_files = set()  # Track files to prevent duplicate processing
    
    def on_created(self, event):
        """Handle file creation events."""
        if event.is_directory:
            return
            
        file_path = Path(event.src_path)
        
        # Only process .md files
        if file_path.suffix.lower() != '.md':
            return
            
        # Skip temporary files
        if file_path.name.startswith('.'):
            return
            
        # Check if we've already processed this file recently
        file_id = f"{file_path.name}_{file_path.stat().st_mtime}"
        if file_id in self.processed_files:
            return
            
        self.processed_files.add(file_id)
        
        # Limit the set size to prevent memory issues
        if len(self.processed_files) > 100:
            # Remove oldest entries
            oldest = list(self.processed_files)[:50]
            for item in oldest:
                self.processed_files.remove(item)
        
        self.logger.info(f"New file detected: {file_path.name}")
        
        # Process the file in a separate thread to not block the file watcher
        import threading
        thread = threading.Thread(target=self.process_file, args=(file_path,))
        thread.daemon = True
        thread.start()
    
    def on_modified(self, event):
        """Handle file modification events."""
        # We'll also monitor modifications in case files are written in stages
        if event.is_directory:
            return
            
        file_path = Path(event.src_path)
        
        # Only process .md files
        if file_path.suffix.lower() != '.md':
            return
            
        # Skip temporary files
        if file_path.name.startswith('.'):
            return
            
        # Small delay to ensure file is fully written
        time.sleep(1)
        
        # Check if file is fully written by comparing size over time
        initial_size = file_path.stat().st_size
        time.sleep(0.5)
        final_size = file_path.stat().st_size
        
        if initial_size == final_size and initial_size > 0:
            file_id = f"{file_path.name}_{file_path.stat().st_mtime}"
            if file_id not in self.processed_files:
                self.processed_files.add(file_id)
                self.logger.info(f"Modified file ready: {file_path.name}")
                
                import threading
                thread = threading.Thread(target=self.process_file, args=(file_path,))
                thread.daemon = True
                thread.start()
    
    def process_file(self, file_path: Path):
        """Process a file through the Ralph Wiggum Loop."""
        try:
            # Wait a moment to ensure file is fully written
            time.sleep(1)
            
            # Execute the Ralph Wiggum Loop
            success = self.ralph_loop.execute_loop(file_path)
            
            if success:
                self.logger.info(f"Successfully processed: {file_path.name}")
            else:
                self.logger.error(f"Failed to process after retries: {file_path.name}")
                
        except Exception as e:
            self.logger.error(f"Error processing file {file_path.name}: {e}")


class SocialMediaHandler(FileSystemEventHandler):
    """Handles social media approval events for the orchestrator."""
    
    def __init__(self):
        self.logger = logging.getLogger("orchestrator")
    
    def on_created(self, event):
        """Handle file creation events in the Approved directory."""
        if event.is_directory:
            return
            
        file_path = Path(event.src_path)
        
        # Only process .md files that are social media posts
        if file_path.suffix.lower() != '.md':
            return
            
        # Check if it's a social media post file
        content = file_path.read_text(encoding='utf-8')
        if 'Omni-Channel Social Post' in content:
            self.logger.info(f"Social media post approved: {file_path.name}")
            # Process the social media post
            self.process_social_post(file_path)
    
    def process_social_post(self, file_path: Path):
        """Process a social media post by posting to various platforms."""
        try:
            self.logger.info(f"Processing social media post: {file_path.name}")
            
            # Read the content to extract details
            content = file_path.read_text(encoding='utf-8')
            
            # Extract image URL
            import re
            image_match = re.search(r'image_url:\s*["\']([^"\']+)["\']', content)
            image_url = image_match.group(1) if image_match else None
            
            # Extract captions
            linkedin_match = re.search(r'## LinkedIn\s*\n(.+?)(?=##|$)', content, re.DOTALL)
            twitter_match = re.search(r'## Twitter\s*\n(.+?)(?=##|$)', content, re.DOTALL)
            facebook_match = re.search(r'## Facebook\s*\n(.+?)(?=---|$)', content, re.DOTALL)
            
            linkedin_caption = linkedin_match.group(1).strip() if linkedin_match else ""
            twitter_caption = twitter_match.group(1).strip() if twitter_match else ""
            facebook_caption = facebook_match.group(1).strip() if facebook_match else ""
            
            # In a real implementation, we would post to the actual platforms
            # For now, we'll just log the action
            self.logger.info(f"Would post to LinkedIn: {linkedin_caption[:50]}...")
            self.logger.info(f"Would post to Twitter: {twitter_caption[:50]}...")
            self.logger.info(f"Would post to Facebook: {facebook_caption[:50]}...")
            
            # Move the file to Done after processing
            done_path = DONE_DIR / file_path.name
            file_path.rename(done_path)
            self.logger.info(f"Social media post processed and moved to Done: {file_path.name}")
            
        except Exception as e:
            self.logger.error(f"Error processing social media post {file_path.name}: {e}")


class Orchestrator:
    """Main orchestrator class."""

    def __init__(self):
        self.logger = logging.getLogger("orchestrator")
        self.observer = Observer()
        self.handler = OrchestratorHandler()
        self.social_handler = SocialMediaHandler()

    def run_ceo_briefing_generator(self):
        """Run the CEO briefing generator."""
        try:
            self.logger.info("Running CEO Briefing Generator...")
            cmd = [sys.executable, str(Path(__file__).parent / "ceo_briefing_generator.py")]
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=300  # 5 minute timeout
            )

            if result.returncode == 0:
                self.logger.info("CEO Briefing Generator completed successfully")
            else:
                self.logger.error(f"CEO Briefing Generator failed: {result.stderr}")

        except subprocess.TimeoutExpired:
            self.logger.error("CEO Briefing Generator timed out")
        except Exception as e:
            self.logger.error(f"Error running CEO Briefing Generator: {e}")

    def run_scheduler(self):
        """Run the scheduler in a separate thread."""
        self.logger.info("Scheduler thread started")
        while True:
            schedule.run_pending()
            time.sleep(60)  # Check every minute

    def start(self):
        """Start the orchestrator."""
        self.logger.info("=" * 60)
        self.logger.info("ACTIVE BRAIN ORCHESTRATOR STARTING")
        self.logger.info("=" * 60)
        self.logger.info(f"Monitoring: {NEEDS_ACTION_DIR}")
        self.logger.info(f"Needs Action: {NEEDS_ACTION_DIR}")
        self.logger.info(f"In Progress: {IN_PROGRESS_DIR}")
        self.logger.info(f"Done: {DONE_DIR}")
        self.logger.info(f"Pending Approval: {PENDING_APPROVAL_DIR}")
        self.logger.info(f"Approved: {APPROVED_DIR}")
        self.logger.info(f"Logs: {LOGS_DIR}")
        self.logger.info("=" * 60)

        # Schedule the CEO briefing generator to run every Sunday at 11:59 PM
        schedule.every().sunday.at("23:59").do(self.run_ceo_briefing_generator)
        self.logger.info("Scheduled CEO Briefing Generator for every Sunday at 23:59")

        # Schedule other periodic tasks if needed
        # Example: schedule.every().hour.do(self.periodic_cleanup)

        # Schedule the scheduler to run
        import threading
        scheduler_thread = threading.Thread(target=self.run_scheduler, daemon=True)
        scheduler_thread.start()

        # Schedule the event handlers
        self.observer.schedule(self.handler, str(NEEDS_ACTION_DIR), recursive=False)
        self.observer.schedule(self.social_handler, str(APPROVED_DIR), recursive=False)
        self.observer.start()

        self.logger.info("Orchestrator started. Monitoring for new files...")

        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            self.logger.info("Shutdown requested...")
            self.stop()

    def stop(self):
        """Stop the orchestrator."""
        self.observer.stop()
        self.observer.join()
        self.logger.info("Orchestrator stopped.")


def main():
    """Main entry point."""
    # Setup logging
    setup_logging()
    
    # Create and start orchestrator
    orchestrator = Orchestrator()
    orchestrator.start()


if __name__ == "__main__":
    main()