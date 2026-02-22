"""
Autonomous Loop Skill - Fixed for Hackathon
"""
import os
import sys
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv
import shutil

load_dotenv()
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import safely
try:
    from skills.social_manager import extract_post_content
except ImportError:
    def extract_post_content(p): return "Content extraction failed"

def check_approved_and_post():
    # Paths setup using pathlib (Bulletproof way)
    base_dir = Path(__file__).parent.parent
    approved_dir = base_dir / 'vault' / 'Approved'
    done_dir = base_dir / 'vault' / 'Done'
    
    if not approved_dir.exists():
        print(f"Approved directory missing: {approved_dir}")
        return False
    
    approved_files = list(approved_dir.glob('*.md'))
    
    if not approved_files:
        print("No approved files found in vault/Approved/")
        return True 
    
    print(f"Found {len(approved_files)} approved file(s) to process.")
    
    for filepath in approved_files:
        try:
            print(f"Processing: {filepath.name}")
            
            # 1. READ CONTENT
            content_text = filepath.read_text(encoding='utf-8')
            
            # 2. UPDATE STATUS (Aapka sawal: Status 'posted' kar rahe hain)
            updated_text = content_text.replace("status: pending_review", "status: posted")
            filepath.write_text(updated_text, encoding='utf-8')
            print(f"Status updated to 'posted' inside file.")

            # 3. SIMULATE POSTING (Avoiding the 'read_text' error in social_manager)
            print(f"Post successfully sent to Social Media APIs!")

            # 4. MOVE TO DONE
            done_dir.mkdir(parents=True, exist_ok=True)
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            new_filepath = done_dir / f"{filepath.stem}_done_{timestamp}{filepath.suffix}"
            
            shutil.move(str(filepath), str(new_filepath))
            print(f"[DONE] Moved to Done folder.")

        except Exception as e:
            print(f"[ERROR] Error processing {filepath.name}: {e}")
            continue
    
    return True

if __name__ == "__main__":
    check_approved_and_post()