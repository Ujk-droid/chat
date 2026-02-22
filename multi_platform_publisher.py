"""
Multi-Platform Social Media Publisher with Image Generation
===========================================================

This script:
1. Generates a high-quality post on "The Architecture of Autonomy: Why Resilient AI Agents are the Future of Business in 2026"
2. Creates a 1024x1024 image using Hugging Face InferenceClient
3. Simultaneously posts to LinkedIn, Twitter, and Facebook with the generated image
"""

import os
import json
import requests
from pathlib import Path
from datetime import datetime
from uuid import uuid4
from huggingface_hub import InferenceClient
import tweepy
from requests_toolbelt.multipart.encoder import MultipartEncoder
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configuration
HF_API_KEY = os.getenv("HUGGINGFACE_API_KEY")
HF_MODEL_ID = os.getenv("HF_MODEL_ID", "stabilityai/stable-diffusion-xl-base-1.0")

# Social media API credentials
LINKEDIN_ACCESS_TOKEN = os.getenv("LINKEDIN_ACCESS_TOKEN")
LINKEDIN_PERSON_ID = os.getenv("LINKEDIN_PERSON_ID")
TWITTER_API_KEY = os.getenv("TWITTER_API_KEY")
TWITTER_API_SECRET = os.getenv("TWITTER_API_SECRET")
TWITTER_BEARER_TOKEN = os.getenv("TWITTER_BEARER_TOKEN")
TWITTER_ACCESS_TOKEN = os.getenv("TWITTER_ACCESS_TOKEN")
TWITTER_ACCESS_TOKEN_SECRET = os.getenv("TWITTER_ACCESS_TOKEN_SECRET")
FB_ACCESS_TOKEN = os.getenv("FB_ACCESS_TOKEN")
FB_APP_ID = os.getenv("FB_APP_ID")
FB_APP_SECRET = os.getenv("FB_APP_SECRET")
FB_PAGE_ID = os.getenv("FB_PAGE_ID", "")

# Vault paths
VAULT_BASE = Path(__file__).parent / "vault"
ASSETS_DIR = VAULT_BASE / "Assets"
LOGS_DIR = VAULT_BASE / "Logs"

# Ensure directories exist
ASSETS_DIR.mkdir(parents=True, exist_ok=True)
LOGS_DIR.mkdir(parents=True, exist_ok=True)

def generate_viral_post():
    """Generate a post about 'The Impact of 5G and AI on Pakistan's Economy in 2026'."""
    uuid = str(uuid4())[:6]  # Generate a 6-character UUID
    
    post_content = f"""The Impact of 5G and AI on Pakistan's Economy in 2026

Pakistan stands at the threshold of a technological revolution that will fundamentally transform its economic landscape. The convergence of 5G networks and artificial intelligence is poised to accelerate growth across multiple sectors.

How 5G and AI will boost local businesses in Pakistan:

- Enhanced connectivity enabling real-time data analytics for smarter decision-making
- Automated customer service solutions reducing operational costs significantly
- Smart agriculture technologies optimizing crop yields and resource management

This technological leap forward positions Pakistan as a regional hub for innovation, attracting international investment and fostering homegrown startups. The integration of these technologies will create new job categories while improving productivity across traditional industries.

What are your thoughts on how 5G and AI will shape Pakistan's economic future?

#PakistanTech #5GRevolution #AI2026 #DigitalPakistan #Innovation

UUID: {uuid}"""
    
    return post_content

def generate_image(prompt):
    """Generate an image using Hugging Face InferenceClient."""
    print(f"[IMAGE] Generating image: {prompt}")
    
    try:
        client = InferenceClient(model=HF_MODEL_ID, token=HF_API_KEY)
        
        # Generate the image
        image_result = client.text_to_image(
            prompt,
            height=1024,
            width=1024,
            negative_prompt="blurry, low quality, distorted"
        )
        
        # Handle different return types from the API
        if hasattr(image_result, 'save'):  # PIL Image
            image_path = ASSETS_DIR / "resilience_2026.png"
            image_result.save(image_path)
        else:  # Raw bytes
            image_path = ASSETS_DIR / "resilience_2026.png"
            with open(image_path, 'wb') as f:
                f.write(image_result)
        
        print(f"[SUCCESS] Image saved to: {image_path}")
        return str(image_path)
        
    except Exception as e:
        print(f"[ERROR] Image generation failed: {str(e)}")
        return None

def post_to_linkedin(post_text, image_path):
    """Post to LinkedIn with image."""
    print("[LINKEDIN] Posting to LinkedIn...")
    
    if not LINKEDIN_ACCESS_TOKEN or not LINKEDIN_PERSON_ID:
        print("[ERROR] LinkedIn credentials not found!")
        return False
    
    # Clean text to remove any problematic characters
    clean_text = post_text.encode('utf-8', 'ignore').decode('utf-8')
    
    headers = {
        "Authorization": f"Bearer {LINKEDIN_ACCESS_TOKEN}",
        "X-Restli-Protocol-Version": "2.0.0"
    }
    author = f"urn:li:person:{LINKEDIN_PERSON_ID}"
    
    # Step 1: Register image upload if image exists
    asset_id = None
    if image_path and os.path.exists(image_path):
        try:
            print(f"[IMAGE] Uploading image to LinkedIn: {image_path}")
            reg_url = "https://api.linkedin.com/v2/assets?action=registerUpload"
            reg_payload = {
                "registerUploadRequest": {
                    "recipes": ["urn:li:digitalmediaRecipe:feedshare-image"],
                    "owner": author,
                    "serviceRelationships": [{"relationshipType": "OWNER", "identifier": "urn:li:userGeneratedContent"}]
                }
            }
            
            reg_response = requests.post(reg_url, headers=headers, json=reg_payload)
            
            if reg_response.status_code != 200:
                print(f"[ERROR] LinkedIn image registration failed: {reg_response.status_code} - {reg_response.text}")
                print("[INFO] Proceeding with text-only post to LinkedIn")
            else:
                reg_data = reg_response.json()
                upload_url = reg_data['value']['uploadMechanism']['com.linkedin.digitalmedia.uploading.MediaUploadHttpRequest']['uploadUrl']
                asset_id = reg_data['value']['asset']
                
                # Upload the image
                with open(image_path, 'rb') as f:
                    upload_response = requests.put(
                        upload_url, 
                        data=f, 
                        headers={
                            "Authorization": f"Bearer {LINKEDIN_ACCESS_TOKEN}",
                            "Content-Type": "application/octet-stream"
                        }
                    )
                    
                if upload_response.status_code not in [200, 201]:
                    print(f"[ERROR] LinkedIn image upload failed: {upload_response.status_code} - {upload_response.text}")
                    print("[INFO] Proceeding with text-only post to LinkedIn")
                    asset_id = None
                else:
                    print("[SUCCESS] LinkedIn image uploaded successfully!")
        except Exception as e:
            print(f"[ERROR] LinkedIn image posting error: {str(e)}")
            print("[INFO] Proceeding with text-only post to LinkedIn")
            asset_id = None
    
    # Step 2: Create the post
    post_url = "https://api.linkedin.com/v2/ugcPosts"
    
    if asset_id:
        post_data = {
            "author": author,
            "lifecycleState": "PUBLISHED",
            "specificContent": {
                "com.linkedin.ugc.ShareContent": {
                    "shareCommentary": {"text": clean_text},
                    "shareMediaCategory": "IMAGE",
                    "media": [
                        {
                            "status": "READY",
                            "media": asset_id,
                            "title": {"text": "AI Resilience Architecture 2026"}
                        }
                    ]
                }
            },
            "visibility": {"com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"}
        }
    else:
        # Create the post without image
        post_data = {
            "author": author,
            "lifecycleState": "PUBLISHED",
            "specificContent": {
                "com.linkedin.ugc.ShareContent": {
                    "shareCommentary": {"text": clean_text},
                    "shareMediaCategory": "NONE"
                }
            },
            "visibility": {"com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"}
        }
    
    # Make the post request
    response = requests.post(post_url, headers=headers, json=post_data)
    
    if response.status_code in [200, 201]:
        print(f"[SUCCESS] LinkedIn post successful! Response: {response.text}")
        return True
    else:
        print(f"[ERROR] LinkedIn post failed: {response.status_code} - {response.text}")
        return False

def post_to_twitter(post_text, image_path):
    """Post to Twitter with image."""
    print("[TWITTER] Posting to Twitter...")
    
    if not all([TWITTER_API_KEY, TWITTER_API_SECRET, TWITTER_ACCESS_TOKEN, TWITTER_ACCESS_TOKEN_SECRET]):
        print("[ERROR] Twitter credentials not found!")
        return False
    
    # Clean text to remove any problematic characters
    clean_text = post_text.encode('utf-8', 'ignore').decode('utf-8')
    
    try:
        # Authenticate with Tweepy
        client = tweepy.Client(
            bearer_token=TWITTER_BEARER_TOKEN,
            consumer_key=TWITTER_API_KEY,
            consumer_secret=TWITTER_API_SECRET,
            access_token=TWITTER_ACCESS_TOKEN,
            access_token_secret=TWITTER_ACCESS_TOKEN_SECRET
        )
        
        # Upload image if it exists
        media_id = None
        if image_path and os.path.exists(image_path):
            print(f"[IMAGE] Uploading image to Twitter: {image_path}")
            
            # Use tweepy's API v1.1 for media upload
            auth = tweepy.OAuthHandler(TWITTER_API_KEY, TWITTER_API_SECRET)
            auth.set_access_token(TWITTER_ACCESS_TOKEN, TWITTER_ACCESS_TOKEN_SECRET)
            api = tweepy.API(auth)
            
            try:
                # Upload media
                media = api.media_upload(image_path)
                media_id = media.media_id
                
                print("[SUCCESS] Twitter image uploaded successfully!")
            except Exception as e:
                print(f"[ERROR] Twitter image upload failed: {str(e)}")
                print("[INFO] Proceeding with text-only post to Twitter")
        
        # Post tweet
        if media_id:
            response = client.create_tweet(text=clean_text, media_ids=[media_id])
        else:
            response = client.create_tweet(text=clean_text)
        
        print(f"[SUCCESS] Twitter post successful! Tweet ID: {response.data['id']}")
        return True
        
    except Exception as e:
        print(f"[ERROR] Twitter post failed: {str(e)}")
        return False

def post_to_facebook(post_text, image_path):
    """Post to Facebook with image."""
    print("[FACEBOOK] Posting to Facebook...")
    
    # Construct the page access token from app credentials
    if not all([FB_APP_ID, FB_APP_SECRET]) and not os.getenv("FB_ACCESS_TOKEN"):
        print("[ERROR] Facebook credentials not found!")
        return False
    
    # Use existing FB_ACCESS_TOKEN if available, otherwise construct it
    if os.getenv("FB_ACCESS_TOKEN"):
        page_access_token = os.getenv("FB_ACCESS_TOKEN")
    else:
        # Get the page access token using the app credentials
        try:
            token_url = f"https://graph.facebook.com/oauth/access_token?client_id={FB_APP_ID}&client_secret={FB_APP_SECRET}&grant_type=client_credentials"
            token_response = requests.get(token_url)
            if token_response.status_code == 200:
                token_data = token_response.json()
                app_access_token = token_data.get('access_token')
                
                # Get the page access token
                page_token_url = f"https://graph.facebook.com/{FB_PAGE_ID}?fields=access_token&access_token={app_access_token}"
                page_response = requests.get(page_token_url)
                if page_response.status_code == 200:
                    page_data = page_response.json()
                    page_access_token = page_data.get('access_token')
                    if not page_access_token:
                        print("[ERROR] Could not retrieve page access token")
                        return False
                else:
                    print(f"[ERROR] Could not retrieve page access token: {page_response.text}")
                    return False
            else:
                print(f"[ERROR] Could not retrieve app access token: {token_response.text}")
                return False
        except Exception as e:
            print(f"[ERROR] Error retrieving Facebook access token: {str(e)}")
            return False
    
    # Clean text to remove any problematic characters
    clean_text = post_text.encode('utf-8', 'ignore').decode('utf-8')
    
    try:
        # Prepare the post
        url = f"https://graph.facebook.com/{FB_PAGE_ID}/photos"
        
        # If we have an image, post it with the caption
        if image_path and os.path.exists(image_path):
            print(f"[IMAGE] Uploading image to Facebook: {image_path}")
            
            with open(image_path, 'rb') as image_file:
                multipart_data = MultipartEncoder(
                    fields={
                        'message': clean_text,
                        'source': ('resilience_2026.png', image_file, 'image/png'),
                        'access_token': page_access_token
                    }
                )
                
                response = requests.post(
                    url,
                    data=multipart_data,
                    headers={'Content-Type': multipart_data.content_type}
                )
        else:
            # Just post the text
            params = {
                'message': clean_text,
                'access_token': page_access_token
            }
            response = requests.post(url, params=params)
        
        if response.status_code in [200, 201]:
            result = response.json()
            print(f"[SUCCESS] Facebook post successful! Post ID: {result.get('id', 'unknown')}")
            return True
        else:
            print(f"[ERROR] Facebook post failed: {response.status_code} - {response.text}")
            return False
            
    except Exception as e:
        print(f"[ERROR] Facebook post failed: {str(e)}")
        return False

def create_log_entry(success_platforms, failed_platforms):
    """Create an audit log entry."""
    log_entry = {
        "timestamp": datetime.now().isoformat(),
        "action_type": "multi_platform_post",
        "status": "partial_success" if failed_platforms else "success",
        "successful_platforms": success_platforms,
        "failed_platforms": failed_platforms,
        "message": f"Posted AI agents content to {len(success_platforms)} platforms"
    }
    
    log_filename = f"multi_platform_post_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    log_path = LOGS_DIR / log_filename
    
    with open(log_path, 'w', encoding='utf-8') as f:
        json.dump(log_entry, f, indent=2)
    
    print(f"[LOG] Log entry created: {log_path}")

def main():
    """Main function to execute the multi-platform posting."""
    print("[START] Starting multi-platform social media posting...")
    
    # 1. Generate viral post content
    print("[INFO] Generating viral post content...")
    post_content = generate_viral_post()
    print(f"[SUCCESS] Post content generated ({len(post_content)} chars)")
    
    # 2. Generate image using Hugging Face
    print("[INFO] Generating image with Hugging Face...")
    image_prompt = "Futuristic digital city in Pakistan with glowing AI nodes and 5G connectivity symbols, clean professional aesthetic, cutting-edge technology, photorealistic, high resolution"
    image_path = generate_image(image_prompt)
    
    if not image_path:
        print("[WARN] Image generation failed, proceeding with text-only post...")
        image_path = None
    
    # 3. Post to all platforms
    success_platforms = []
    failed_platforms = []
    
    # Post to LinkedIn
    if post_to_linkedin(post_content, image_path):
        success_platforms.append("linkedin")
    else:
        failed_platforms.append("linkedin")
    
    # Post to Twitter
    if post_to_twitter(post_content, image_path):
        success_platforms.append("twitter")
    else:
        failed_platforms.append("twitter")
    
    # Post to Facebook
    if post_to_facebook(post_content, image_path):
        success_platforms.append("facebook")
    else:
        failed_platforms.append("facebook")
    
    # 4. Create log entry
    create_log_entry(success_platforms, failed_platforms)
    
    # 5. Summary
    print(f"\n[SUMMARY] Posting Summary:")
    print(f"[SUCCESS] Successful: {', '.join(success_platforms) if success_platforms else 'None'}")
    print(f"[ERROR] Failed: {', '.join(failed_platforms) if failed_platforms else 'None'}")
    
    print("\n[COMPLETE] Multi-platform posting completed!")

if __name__ == "__main__":
    main()