import os
import re
import requests
from pathlib import Path
from dotenv import load_dotenv
from twilio.rest import Client

load_dotenv()

# Config
ACCESS_TOKEN = os.getenv("LINKEDIN_ACCESS_TOKEN")
PERSON_ID = os.getenv("LINKEDIN_PERSON_ID")
VAULT_BASE = Path(__file__).parent / "vault"  # Using relative path
APPROVED_DIR = VAULT_BASE / "Approved"
DONE_DIR = VAULT_BASE / "Done"

# DRY_RUN: Set to False to actually post to LinkedIn
DRY_RUN = False

# Twilio Config - Explicit WhatsApp formatting
TWILIO_SID = os.getenv('TWILIO_ACCOUNT_SID')
TWILIO_TOKEN = os.getenv('TWILIO_AUTH_TOKEN')
TWILIO_WHATSAPP_NUMBER = os.getenv('TWILIO_WHATSAPP_NUMBER', '+14155238886')
CEO_PHONE_NUMBER = os.getenv('CEO_PHONE_NUMBER', '+923298388739')

# Explicitly format as whatsapp:+number
FROM_WHATSAPP = f"whatsapp:{TWILIO_WHATSAPP_NUMBER}"
CEO_PHONE = f"whatsapp:{CEO_PHONE_NUMBER}"

twilio_client = Client(TWILIO_SID, TWILIO_TOKEN)

def send_whatsapp_status(message):
    try:
        twilio_client.messages.create(body=message, from_=FROM_WHATSAPP, to=CEO_PHONE)
        print("📲 WhatsApp notification sent!")
    except Exception as e:
        print(f"⚠️ WhatsApp Notify Error: {e}")

def publish_to_linkedin(text, image_path=None):
    # Check DRY_RUN mode
    if DRY_RUN:
        print("[DRY_RUN] Skipping actual LinkedIn post - dry run mode is enabled")
        print(f"[DRY_RUN] Would post: {text[:100]}...")
        return True, "Dry run - no actual post made"
    
    headers = {
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "X-Restli-Protocol-Version": "2.0.0"
    }
    author = f"urn:li:person:{PERSON_ID}"

    print(f"DEBUG: Using ACCESS_TOKEN: {ACCESS_TOKEN[:20]}..." if ACCESS_TOKEN else "DEBUG: ACCESS_TOKEN is None!")
    print(f"DEBUG: Using PERSON_ID: {PERSON_ID}")
    print(f"DEBUG: Author URN: {author}")
    # Avoid printing text with emojis directly to console
    clean_text = text.encode('ascii', errors='ignore').decode('ascii')
    print(f"DEBUG: Text to post: {clean_text[:100]}...")

    asset_id = None
    if image_path and os.path.exists(image_path):
        try:
            print(f"Uploading image: {image_path}")
            reg_url = "https://api.linkedin.com/v2/assets?action=registerUpload"
            reg_payload = {
                "registerUploadRequest": {
                    "recipes": ["urn:li:digitalmediaRecipe:feedshare-image"],
                    "owner": author,
                    "serviceRelationships": [{"relationshipType": "OWNER", "identifier": "urn:li:userGeneratedContent"}]
                }
            }
            reg_res = requests.post(reg_url, headers=headers, json=reg_payload).json()
            upload_url = reg_res['value']['uploadMechanism']['com.linkedin.digitalmedia.uploading.MediaUploadHttpRequest']['uploadUrl']
            asset_id = reg_res['value']['asset']

            with open(image_path, 'rb') as f:
                requests.put(upload_url, data=f, headers={"Authorization": f"Bearer {ACCESS_TOKEN}"})
            print("Image uploaded successfully!")
        except Exception as e:
            print(f"Image Upload Error: {str(e).encode('ascii', errors='ignore').decode('ascii')}")
            asset_id = None

    post_url = "https://api.linkedin.com/v2/ugcPosts"
    post_data = {
        "author": author,
        "lifecycleState": "PUBLISHED",
        "specificContent": {
            "com.linkedin.ugc.ShareContent": {
                "shareCommentary": {"text": text},
                "shareMediaCategory": "IMAGE" if asset_id else "NONE",
            }
        },
        "visibility": {"com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"}
    }

    if asset_id:
        post_data["specificContent"]["com.linkedin.ugc.ShareContent"]["media"] = [
            {"status": "READY", "media": asset_id, "title": {"text": "AI Generated Visual"}}
        ]

    print(f"DEBUG: Making POST request to {post_url}")
    print(f"DEBUG: Headers: {headers}")
    # Avoid printing payload with emojis directly to console
    clean_payload = str(post_data).encode('ascii', errors='ignore').decode('ascii')
    print(f"DEBUG: Payload: {clean_payload}")
    
    response = requests.post(post_url, headers=headers, json=post_data)
    print(f"DEBUG: Response Status Code: {response.status_code}")
    print(f"DEBUG: Response Text: {response.text.encode('ascii', errors='ignore').decode('ascii')}")
    
    return response.status_code in [200, 201], response.text

def extract_image_url(content: str) -> str:
    """
    Extract image_url from markdown frontmatter with robust handling of various formats.
    
    Handles:
    - image_url: "path/with/double/quotes"
    - image_url: 'path/with/single/quotes'
    - image_url: null
    - image_url: ""
    - image_url: (empty)
    - HTTP URLs (converts back to local path)
    
    Returns:
        str: Local file path or None if no valid image
    """
    # Try double quotes first
    img_match = re.search(r'image_url:\s*"([^"]*)"', content)
    if not img_match:
        # Try single quotes
        img_match = re.search(r"image_url:\s*'([^']*)'", content)
    if not img_match:
        # Try without quotes (bare value)
        img_match = re.search(r'image_url:\s*([^\s\n]+)', content)
    
    if not img_match:
        return None
    
    image_url = img_match.group(1).strip()
    
    # Handle null, empty, or "null" string
    if not image_url or image_url.lower() in ('null', 'none', ''):
        return None
    
    # Convert HTTP URL back to local path if needed
    # e.g., http://localhost:8000/generated_images/post_123.png -> local path
    if image_url.startswith('http://localhost:8000/generated_images/'):
        filename = image_url.replace('http://localhost:8000/generated_images/', '')
        # Get the generated_images directory relative to this script
        generated_images_dir = Path(__file__).parent / "generated_images"
        local_path = generated_images_dir / filename
        if local_path.exists():
            return str(local_path)
        # Also try absolute path
        abs_path = Path(r"D:\zerofinal\hello\zerohakathon\generated_images") / filename
        if abs_path.exists():
            return str(abs_path)
        return None
    
    # Handle relative paths like "generated_images/post_123.png"
    if image_url.startswith('generated_images/'):
        filename = image_url.replace('generated_images/', '')
        generated_images_dir = Path(__file__).parent / "generated_images"
        local_path = generated_images_dir / filename
        if local_path.exists():
            return str(local_path)
        abs_path = Path(r"D:\zerofinal\hello\zerohakathon\generated_images") / filename
        if abs_path.exists():
            return str(abs_path)
        return None
    
    # Handle Windows paths with backslashes
    if '\\' in image_url or image_url.startswith('generated_images\\'):
        # Normalize the path
        normalized = image_url.replace('\\', '/')
        if normalized.startswith('generated_images/'):
            filename = normalized.replace('generated_images/', '')
            generated_images_dir = Path(__file__).parent / "generated_images"
            local_path = generated_images_dir / filename
            if local_path.exists():
                return str(local_path)
            abs_path = Path(r"D:\zerofinal\hello\zerohakathon\generated_images") / filename
            if abs_path.exists():
                return str(abs_path)
        return None
    
    # Return as-is if it looks like a valid path
    return image_url


def process_queue():
    print(f"[DEBUG] Checking for files in: {APPROVED_DIR}")
    approved_files = list(APPROVED_DIR.glob("*.md"))
    print(f"[DEBUG] Found {len(approved_files)} files to process: {[f.name for f in approved_files]}")

    for md_file in approved_files:
        print(f"[PROCESSING] {md_file.name}")
        content = md_file.read_text(encoding="utf-8")

        # 1. Extract image URL with robust handling
        image_path = extract_image_url(content)
        print(f"[DEBUG] Extracted image path: {image_path}")

        try:
            # 2. Robust Content Extraction logic
            if "## Post Content" in content:
                # Text ko headings ke darmiyan se ya end tak uthao
                post_body = content.split("## Post Content")[1].split("## Image Details")[0]
                # Agar section khali hai (jesa pichli baar line 15 par tha), to heading ke baad ka sab uthao
                if not post_body.strip():
                    post_body = content.split("## Post Content")[1]
            else:
                # Remove YAML frontmatter if present
                if content.startswith("---"):
                    # Find the end of the YAML frontmatter
                    parts = content.split("---", 2)
                    if len(parts) >= 3:
                        post_body = parts[2]  # Content after the second ---
                    else:
                        post_body = content
                else:
                    post_body = content

            # Cleanup: Extra characters aur lines hatana
            post_body = re.sub(r'^---\s*\n.*?\n---\s*\n', '', post_body, flags=re.DOTALL)  # Remove any remaining frontmatter
            post_body = post_body.strip()
            post_body = post_body[:2990]

            if not post_body:
                print(f"[WARNING] No content found in {md_file.name}. Skipping.")
                continue

            # Clean up any problematic characters for Windows encoding
            post_body = post_body.encode('utf-8', errors='ignore').decode('utf-8')

            # 3. Publish
            success, msg = publish_to_linkedin(post_body, image_path)

            if success:
                print(f"[SUCCESS] Posted successfully!")
                # Post live hone ka WhatsApp confirm
                alert_msg = f"*LinkedIn Update:* Your post '{md_file.name}' is now LIVE with content and image!"
                try:
                    send_whatsapp_status(alert_msg)
                except Exception as e:
                    print(f"[WARNING] WhatsApp notification failed: {e}")

                DONE_DIR.mkdir(parents=True, exist_ok=True)
                md_file.rename(DONE_DIR / md_file.name)
            else:
                print(f"[ERROR] LinkedIn Error: {msg}")
                try:
                    send_whatsapp_status(f"*LinkedIn Error:* Failed to post {md_file.name}")
                except Exception as e:
                    print(f"[WARNING] WhatsApp notification failed: {e}")
        except Exception as e:
            print(f"[ERROR] Processing Error: {e}")

if __name__ == "__main__":
    process_queue()