"""
AI Employee - Headless FastAPI Backend (HITL Edition)
=====================================================

This is a headless FastAPI backend that serves as the API layer for the AI Employee.
It provides endpoints for the Next.js frontend to interact with the AI employee system.

Features:
1. Data Access (The Vault): GET /api/vault/list - Returns JSON with filename, category, and timestamp
2. Workflow Actions: POST /api/vault/move - Moves files between folders
3. Odoo Integration: GET /api/odoo/summary - Returns business data from Odoo
4. System Monitoring: GET /api/system/health - Returns system metrics
5. CORS enabled for Next.js frontend (http://localhost:3000)
"""

import sys
import os
sys.path.append('/usr/local/lib/python3.9/site-packages')
sys.path.append('/home/opc/.local/lib/python3.9/site-packages')

import time
import json
import shutil
import logging
import urllib.request
import urllib.error
from pathlib import Path
from datetime import datetime
from typing import Callable
from contextlib import asynccontextmanager

# FastAPI imports
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware

# Import WhatsApp connector for notifications
try:
    from whatsapp_connector import send_alert
except ImportError:
    send_alert = None
    print("Warning: Could not import WhatsApp connector. LinkedIn posting notifications will be disabled.")

# Project root - all paths relative to this
PROJECT_ROOT = Path(".")
sys.path.insert(0, str(PROJECT_ROOT))

from dotenv import load_dotenv
load_dotenv(PROJECT_ROOT / ".env")

# Configure logging
LOG_DIR = PROJECT_ROOT / "logs"
LOG_DIR.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_DIR / "ai_employee.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Import skills
from skills import social_manager, email_manager

# Import Odoo connector for database operations
from odoo_connector import OdooDBLogger, OdooConnector

# Define vault path and folders to watch
VAULT_PATH = Path(os.getenv("VAULT_PATH", str(PROJECT_ROOT / "vault")))
FOLDERS_TO_WATCH = ["Needs_Action", "Approved", "In_Progress", "Done", "Inbox", "Pending_Approval"]

# Global variable to store Odoo connector
odoo_connector = None


# =============================================================================
# LinkedIn API Integration
# =============================================================================

class LinkedInPoster:
    """Handles posting to LinkedIn via API."""

    def __init__(self):
        self.access_token = os.getenv("LINKEDIN_ACCESS_TOKEN")
        self.api_base = "https://api.linkedin.com/v2"

    def _get_user_urn(self) -> str:
        """Get the authenticated user's URN."""
        if not self.access_token:
            raise ValueError("LINKEDIN_ACCESS_TOKEN not set in .env")

        url = f"{self.api_base}/userinfo"
        headers = {
            "Authorization": f"Bearer {self.access_token}",
        }

        request = urllib.request.Request(url, headers=headers)

        try:
            with urllib.request.urlopen(request) as response:
                data = json.loads(response.read().decode())
                return f"urn:li:person:{data['sub']}"
        except urllib.error.HTTPError as e:
            error_body = e.read().decode()
            raise Exception(f"Failed to get user info: {e.code} - {error_body}")

    def post(self, content: str) -> dict:
        """
        Post content to LinkedIn.

        Args:
            content: The text content to post

        Returns:
            dict with success status and post ID or error
        """
        if not self.access_token:
            return {
                "success": False,
                "error": "LINKEDIN_ACCESS_TOKEN not set in .env"
            }

        try:
            # Get user URN
            author_urn = self._get_user_urn()
            logger.info(f"Posting as: {author_urn}")

            # Create post
            url = f"{self.api_base}/ugcPosts"
            headers = {
                "Authorization": f"Bearer {self.access_token}",
                "Content-Type": "application/json",
                "X-Restli-Protocol-Version": "2.0.0",
            }

            payload = {
                "author": author_urn,
                "lifecycleState": "PUBLISHED",
                "specificContent": {
                    "com.linkedin.ugc.ShareContent": {
                        "shareCommentary": {
                            "text": content
                        },
                        "shareMediaCategory": "NONE"
                    }
                },
                "visibility": {
                    "com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"
                }
            }

            data = json.dumps(payload).encode()
            request = urllib.request.Request(url, data=data, headers=headers, method="POST")

            with urllib.request.urlopen(request) as response:
                result = json.loads(response.read().decode())
                post_id = result.get("id", "unknown")
                logger.info(f"Successfully posted to LinkedIn: {post_id}")
                return {
                    "success": True,
                    "post_id": post_id,
                    "error": None
                }

        except urllib.error.HTTPError as e:
            error_body = e.read().decode()
            logger.error(f"LinkedIn API error: {e.code} - {error_body}")
            return {
                "success": False,
                "error": f"HTTP {e.code}: {error_body}",
                "post_id": None
            }
        except Exception as e:
            logger.error(f"Error posting to LinkedIn: {e}")
            return {
                "success": False,
                "error": str(e),
                "post_id": None
            }


# =============================================================================
# AI Employee Orchestrator
# =============================================================================

class AIEmployee:
    """
    The AI Employee orchestrator with HITL workflow.
    Monitors vault/Approved/ and handles posting.
    """

    def __init__(self):
        self.project_root = PROJECT_ROOT
        # Use VAULT_PATH from environment variable for portability
        vault_path_env = os.getenv("VAULT_PATH", str(PROJECT_ROOT / "vault"))
        self.vault_dir = Path(vault_path_env)
        self.inbox_dir = self.vault_dir / "Inbox"
        self.approved_dir = self.vault_dir / "Approved"
        self.done_dir = self.vault_dir / "Done"
        self.needs_action_dir = self.vault_dir / "Needs_Action"

        self.skills_registry: dict[str, Callable] = {}
        self.db_logger = OdooDBLogger()  # Using Odoo ERP for logging
        self.linkedin = LinkedInPoster()

        self._register_skills()
        self._ensure_directories()

    def _ensure_directories(self):
        """Create required directories if they don't exist."""
        for dir_path in [
            self.vault_dir,
            self.inbox_dir,
            self.approved_dir,
            self.done_dir,
            self.needs_action_dir
        ]:
            dir_path.mkdir(parents=True, exist_ok=True)

    def _register_skills(self):
        """Register available skills."""
        self.skills_registry = {
            "social": social_manager.run_skill,
            "email": email_manager.run_skill,
        }
        logger.info(f"Registered skills: {list(self.skills_registry.keys())}")

    def run_skill(self, skill_name: str, action: str = None, **kwargs) -> dict:
        """Execute a registered skill."""
        if skill_name not in self.skills_registry:
            return {
                "success": False,
                "error": f"Unknown skill: {skill_name}. Available: {list(self.skills_registry.keys())}"
            }

        logger.info(f"Running skill: {skill_name} (action: {action})")

        try:
            skill_func = self.skills_registry[skill_name]
            if action:
                result = skill_func(action=action, **kwargs)
            else:
                result = skill_func(**kwargs)

            if result.get("success"):
                logger.info(f"Skill {skill_name} completed successfully")
                # Log draft creation to DB
                if action == "draft" and result.get("file_path"):
                    self.db_logger.log_event(
                        event_type="draft_created",
                        file_name=Path(result["file_path"]).name,
                        status="pending_review",
                        platform="linkedin",
                        post_content=result.get("content"),
                        metadata={"topic": kwargs.get("topic"), "tone": kwargs.get("tone")}
                    )
            else:
                logger.warning(f"Skill {skill_name} failed: {result.get('error')}")

            return result

        except Exception as e:
            logger.error(f"Error running skill {skill_name}: {e}")
            return {"success": False, "error": str(e)}

    def process_approved_posts(self) -> dict:
        """
        Monitor vault/Approved/ and post approved content to LinkedIn.

        Returns:
            dict with processing results
        """
        results = {
            "processed": 0,
            "posted": 0,
            "errors": []
        }

        if not self.approved_dir.exists():
            return results

        # Find LinkedIn drafts in Approved folder
        for file_path in self.approved_dir.glob("LinkedIn_*.md"):
            results["processed"] += 1
            file_name = file_path.name

            logger.info(f"Processing approved post: {file_name}")

            # Log approval event
            self.db_logger.log_event(
                event_type="approved",
                file_name=file_name,
                status="posting",
                platform="linkedin"
            )

            try:
                # Extract post content from markdown file
                post_content = social_manager.extract_post_content(file_path)

                if not post_content:
                    error_msg = "Could not extract post content from file"
                    logger.error(f"{file_name}: {error_msg}")
                    results["errors"].append(f"{file_name}: {error_msg}")
                    self.db_logger.log_event(
                        event_type="error",
                        file_name=file_name,
                        status="failed",
                        platform="linkedin",
                        error_message=error_msg
                    )
                    continue

                # Post to LinkedIn
                post_result = self.linkedin.post(post_content)

                if post_result["success"]:
                    results["posted"] += 1
                    logger.info(f"Successfully posted: {file_name}")

                    # Send WhatsApp notification about successful post
                    if send_alert:
                        try:
                            alert_message = '✅ Sir, your LinkedIn post has been published successfully!'
                            send_alert(alert_message)
                        except Exception as alert_error:
                            logger.error(f"Error sending WhatsApp notification: {alert_error}")

                    # Log successful post
                    self.db_logger.log_event(
                        event_type="posted",
                        file_name=file_name,
                        status="completed",
                        platform="linkedin",
                        post_content=post_content,
                        linkedin_post_id=post_result.get("post_id"),
                        metadata={"posted_at": datetime.now().isoformat()}
                    )

                    # Move to Done folder
                    done_path = self.done_dir / file_name
                    shutil.move(str(file_path), str(done_path))
                    logger.info(f"Moved to Done: {file_name}")

                    # Update the file with posted status
                    self._update_file_status(done_path, post_result.get("post_id"))

                else:
                    error_msg = post_result.get("error", "Unknown error")
                    logger.error(f"Failed to post {file_name}: {error_msg}")
                    results["errors"].append(f"{file_name}: {error_msg}")

                    self.db_logger.log_event(
                        event_type="error",
                        file_name=file_name,
                        status="failed",
                        platform="linkedin",
                        post_content=post_content,
                        error_message=error_msg
                    )

            except Exception as e:
                error_msg = str(e)
                logger.error(f"Error processing {file_name}: {error_msg}")
                results["errors"].append(f"{file_name}: {error_msg}")

                self.db_logger.log_event(
                    event_type="error",
                    file_name=file_name,
                    status="failed",
                    platform="linkedin",
                    error_message=error_msg
                )

        return results

    def _update_file_status(self, file_path: Path, post_id: str):
        """Update the markdown file with posted status."""
        try:
            content = file_path.read_text(encoding="utf-8")

            # Update status line
            content = content.replace(
                "**Status:** Pending Human Review",
                f"**Status:** POSTED to LinkedIn"
            )

            # Add posting info
            posted_info = f"""

---

## Posted Successfully

**Posted At:** {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
**LinkedIn Post ID:** {post_id}
"""
            content += posted_info

            file_path.write_text(content, encoding="utf-8")

        except Exception as e:
            logger.error(f"Error updating file status: {e}")

    def check_pending_tasks(self) -> list:
        """Check vault/Needs_Action for pending tasks."""
        tasks = []
        if self.needs_action_dir.exists():
            for f in self.needs_action_dir.glob("*.md"):
                tasks.append({
                    "file": str(f),
                    "name": f.stem,
                    "created": datetime.fromtimestamp(f.stat().st_ctime)
                })
        return sorted(tasks, key=lambda x: x["created"])

    def run_cycle(self) -> dict:
        """
        Run one cycle of the AI Employee.

        Returns:
            Summary of what was done
        """
        cycle_start = datetime.now()
        logger.info("=" * 50)
        logger.info(f"Starting AI Employee cycle at {cycle_start}")

        results = {
            "cycle_time": str(cycle_start),
            "tasks_found": 0,
            "approved_processed": 0,
            "linkedin_posted": 0,
            "skills_run": [],
            "errors": []
        }

        # 1. Process approved posts (HITL - main workflow)
        logger.info("Checking vault/Approved/ for human-approved posts...")
        approved_results = self.process_approved_posts()
        results["approved_processed"] = approved_results["processed"]
        results["linkedin_posted"] = approved_results["posted"]
        results["errors"].extend(approved_results["errors"])

        if approved_results["posted"] > 0:
            logger.info(f"Posted {approved_results['posted']} approved post(s) to LinkedIn")

        # 2. Check for pending tasks in Needs_Action
        pending = self.check_pending_tasks()
        results["tasks_found"] = len(pending)

        if pending:
            logger.info(f"Found {len(pending)} pending tasks in Needs_Action:")
            for task in pending:
                logger.info(f"  - {task['name']}")

        # 3. Check inbox status
        inbox_count = len(list(self.inbox_dir.glob("*.md")))
        if inbox_count > 0:
            logger.info(f"Inbox has {inbox_count} draft(s) awaiting review")

        # 4. Run email check
        logger.info("Checking for urgent emails...")
        email_result = self.run_skill("email", action="check", max_results=5)
        results["skills_run"].append({
            "skill": "email",
            "success": email_result.get("success", False),
            "details": email_result.get("message") or f"Found {email_result.get('count', 0)} emails"
        })

        if not email_result.get("success"):
            results["errors"].append(f"Email check: {email_result.get('error')}")

        logger.info(f"Cycle completed in {(datetime.now() - cycle_start).seconds}s")
        logger.info("=" * 50)

        return results

    def run_loop(self, interval: int = 60, max_cycles: int = None):
        """Run the AI Employee in a continuous loop (Ralph Wiggum Loop)."""
        logger.info(f"Starting Ralph Wiggum Loop (interval: {interval}s)")
        logger.info("Press Ctrl+C to stop")

        cycle_count = 0

        try:
            while max_cycles is None or cycle_count < max_cycles:
                cycle_count += 1
                logger.info(f"\n{'='*60}")
                logger.info(f"CYCLE {cycle_count}")
                logger.info(f"{'='*60}\n")

                self.run_cycle()

                if max_cycles is None or cycle_count < max_cycles:
                    logger.info(f"Sleeping for {interval} seconds...")
                    time.sleep(interval)

        except KeyboardInterrupt:
            logger.info("\nStopping AI Employee (user interrupt)")

        finally:
            self.db_logger.close()

        logger.info(f"Completed {cycle_count} cycles")

    def cleanup(self):
        """Clean up resources."""
        self.db_logger.close()


# Initialize AI Employee instance
ai_employee = AIEmployee()


def get_file_info(file_path: Path) -> dict:
    """Get file information including name, category, and timestamp."""
    stat = file_path.stat()
    category = file_path.parent.name
    return {
        "filename": file_path.name,
        "category": category,
        "timestamp": datetime.fromtimestamp(stat.st_mtime).isoformat(),
        "size": stat.st_size
    }


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    global odoo_connector
    odoo_connector = OdooConnector()
    odoo_connector.authenticate()
    
    yield
    
    # Shutdown
    ai_employee.cleanup()


# Create FastAPI app with lifespan
app = FastAPI(lifespan=lifespan)

# Add CORS middleware to allow Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # Allow Next.js frontend
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    """Root endpoint to confirm API is running."""
    return {
        "message": "Headless FastAPI Backend for AI Employee",
        "status": "running",
        "description": "This is the headless backend API for the AI Employee system. Use the endpoints below to interact with the system.",
        "endpoints": [
            "/api/vault/list",
            "/api/vault/move",
            "/api/odoo/summary",
            "/api/system/health",
            "/api/briefing/latest",
            "/api/briefing/generate"
        ]
    }


@app.get("/api/vault/list")
async def list_vault_files():
    """Return JSON with filename, category, and timestamp for all files in watched folders."""
    files = []
    
    for folder_name in FOLDERS_TO_WATCH:
        folder_path = VAULT_PATH / folder_name
        if folder_path.exists():
            for file_path in folder_path.iterdir():
                if file_path.is_file():
                    files.append(get_file_info(file_path))
    
    return {"files": files}


@app.post("/api/vault/move")
async def move_file(filename: str, target_folder: str):
    """Move file from current location to target folder using shutil."""
    # Validate target folder
    if target_folder not in FOLDERS_TO_WATCH:
        raise HTTPException(status_code=400, detail=f"Invalid target folder. Valid options: {FOLDERS_TO_WATCH}")
    
    # Find the file in any of the watched folders
    source_path = None
    for folder_name in FOLDERS_TO_WATCH:
        folder_path = VAULT_PATH / folder_name
        file_path = folder_path / filename
        if file_path.exists():
            source_path = file_path
            break
    
    if not source_path:
        raise HTTPException(status_code=404, detail=f"File '{filename}' not found in any watched folder")
    
    # Create target folder if it doesn't exist
    target_path = VAULT_PATH / target_folder
    target_path.mkdir(exist_ok=True)
    
    # Move the file
    destination_path = target_path / filename
    try:
        shutil.move(str(source_path), str(destination_path))
        return {
            "success": True,
            "message": f"File '{filename}' moved to '{target_folder}'",
            "source": str(source_path),
            "destination": str(destination_path)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error moving file: {str(e)}")


@app.get("/api/odoo/summary")
async def get_odoo_summary():
    """Return Odoo summary including unpaid invoices, recent activities, and pending tasks."""
    if not odoo_connector or not odoo_connector.uid:
        raise HTTPException(status_code=500, detail="Not connected to Odoo")
    
    unpaid_invoices_count = odoo_connector.get_unpaid_invoices_count()
    recent_activities = odoo_connector.get_recent_activities()
    pending_tasks = odoo_connector.get_pending_tasks()
    
    return {
        "total_unpaid_invoices": unpaid_invoices_count,
        "recent_activities": recent_activities,
        "pending_tasks": pending_tasks
    }


# System monitoring imports
import psutil


@app.get("/api/system/health")
async def get_system_health():
    """Return system health including CPU usage, RAM, and AI agent status."""
    # Get CPU usage
    cpu_percent = psutil.cpu_percent(interval=1)

    # Get RAM usage
    memory = psutil.virtual_memory()
    ram_percent = memory.percent
    ram_used_gb = round(memory.used / (1024**3), 2)
    ram_total_gb = round(memory.total / (1024**3), 2)

    # Check if the main AI agent script is running
    ai_agent_running = False
    try:
        for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
            try:
                # Handle potential NoneType error for cmdline
                cmdline = proc.info.get('cmdline', [])
                if cmdline:
                    cmdline_str = ' '.join(cmdline)
                    if 'main.py' in cmdline_str and 'python' in cmdline_str.lower():
                        ai_agent_running = True
                        break
            except (psutil.NoSuchProcess, psutil.AccessDenied, AttributeError):
                # Process disappeared or access denied, continue to next
                continue
    except Exception as e:
        print(f"Error checking AI agent status: {e}")

    return {
        "cpu_usage_percent": cpu_percent,
        "ram_usage_percent": ram_percent,
        "ram_used_gb": ram_used_gb,
        "ram_total_gb": ram_total_gb,
        "ai_agent_running": ai_agent_running,
        "timestamp": datetime.now().isoformat()
    }


# =============================================================================
# CEO Briefing API
# =============================================================================

BRIEFINGS_DIR = PROJECT_ROOT / "briefings"


@app.get("/api/briefing/latest")
async def get_latest_briefing():
    """Return the latest CEO briefing markdown file."""
    try:
        # Ensure briefings directory exists
        BRIEFINGS_DIR.mkdir(exist_ok=True)

        # Find all markdown files in briefings folder
        markdown_files = list(BRIEFINGS_DIR.glob("*.md"))

        if not markdown_files:
            return {
                "exists": False,
                "content": "",
                "current_day": datetime.now().strftime("%A")
            }

        # Get the most recently modified file
        latest_file = max(markdown_files, key=lambda f: f.stat().st_mtime)

        # Read the file content
        content = latest_file.read_text(encoding="utf-8")

        return {
            "exists": True,
            "content": content,
            "current_day": datetime.now().strftime("%A")
        }

    except Exception as e:
        logger.error(f"Error reading briefing: {e}")
        return {
            "exists": False,
            "content": "",
            "current_day": datetime.now().strftime("%A")
        }


@app.post("/api/briefing/generate")
async def generate_briefing():
    """Trigger briefing generation (placeholder for future implementation)."""
    try:
        BRIEFINGS_DIR.mkdir(exist_ok=True)

        # Create a new briefing file with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        briefing_file = BRIEFINGS_DIR / f"briefing_{timestamp}.md"

        current_day = datetime.now().strftime("%A")

        content = f"""---
generated_at: {datetime.now().isoformat()}
day: {current_day}
---

## CEO Daily Briefing

**Date:** {datetime.now().strftime("%Y-%m-%d")}
**Day:** {current_day}

### System Status
- System is ready.
- Intelligence gathering in progress.
- No critical alerts for this hour.

### Recent Activity
- Briefing generated automatically.
"""

        briefing_file.write_text(content, encoding="utf-8")
        logger.info(f"Generated briefing: {briefing_file}")

        return {
            "success": True,
            "message": "Briefing generated successfully",
            "file": str(briefing_file)
        }

    except Exception as e:
        logger.error(f"Error generating briefing: {e}")
        raise HTTPException(status_code=500, detail=f"Error generating briefing: {str(e)}")


def main():
    parser = argparse.ArgumentParser(
        description="AI Employee - Autonomous Task Runner with HITL",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
HITL Workflow:
  1. Draft posts are created in vault/Inbox/
  2. Human reviews and moves approved posts to vault/Approved/
  3. This script posts approved content to LinkedIn
  4. Posted files are moved to vault/Done/
  5. All actions are logged to Neon PostgreSQL

Examples:
  # Run a single cycle
  python main.py

  # Run in continuous loop (checks every 60 seconds)
  python main.py --loop --interval 60

  # Create a LinkedIn draft (saved to Inbox for review)
  python main.py --skill social --action draft --topic "AI productivity"

  # Check for urgent emails
  python main.py --skill email --action check

Ralph Wiggum Loop (continuous):
  # PowerShell
  while ($true) { python main.py; Start-Sleep 60 }

  # Bash
  while true; do python main.py; sleep 60; done
        """
    )

    parser.add_argument("--loop", action="store_true", help="Run in continuous loop mode")
    parser.add_argument("--interval", type=int, default=60, help="Seconds between cycles (default: 60)")
    parser.add_argument("--max-cycles", type=int, default=None, help="Maximum cycles (default: infinite)")
    parser.add_argument("--skill", type=str, choices=["social", "email"], help="Run a specific skill")
    parser.add_argument("--action", type=str, help="Action for the skill")
    parser.add_argument("--topic", type=str, help="Topic for social skill")
    parser.add_argument("--tone", type=str, default="professional", help="Tone for social skill")

    args = parser.parse_args()

    employee = AIEmployee()

    try:
        # Run specific skill if requested
        if args.skill:
            kwargs = {}
            if args.topic:
                kwargs["topic"] = args.topic
            if args.tone:
                kwargs["tone"] = args.tone

            result = employee.run_skill(args.skill, action=args.action, **kwargs)
            print(f"\nResult: {json.dumps(result, indent=2)}")
            return

        # Run in loop mode or single cycle
        if args.loop:
            employee.run_loop(interval=args.interval, max_cycles=args.max_cycles)
        else:
            result = employee.run_cycle()
            print(f"\nCycle Summary:")
            print(f"  Approved posts processed: {result['approved_processed']}")
            print(f"  Posted to LinkedIn: {result['linkedin_posted']}")
            print(f"  Pending tasks: {result['tasks_found']}")
            if result['errors']:
                print(f"  Errors: {result['errors']}")

    finally:
        employee.cleanup()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
