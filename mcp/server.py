"""
MCP Server - Multi-Channel Platform Tools
==========================================

This server registers tools for:
- generate_image: Generate images based on prompts
- check_emails: Check for urgent emails
- post_to_socials: Post to LinkedIn, Facebook, and Twitter
- get_odoo_report: Get Odoo reports
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv
import logging
from flask import Flask, request, jsonify
import json

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/mcp_server.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# Import required modules
from skills.email_manager import check_urgent_emails
from skills.social_manager import check_platform_availability
from whatsapp_connector import send_alert, send_ai_report
from generate_image_and_post import generate_image, create_markdown_draft

# Import standard libraries
import requests
import time
from datetime import datetime
from pathlib import Path as StdPath


def authenticate_request():
    """Authenticate API requests using API key."""
    api_key = request.headers.get('X-API-Key') or request.args.get('api_key')
    expected_api_key = os.getenv('API_KEY')
    
    if not expected_api_key or api_key != expected_api_key:
        logger.warning(f"Unauthorized access attempt from {request.remote_addr}")
        return False
    return True


def generate_image_tool(prompt: str, topic: str = "AI Employee Post") -> dict:
    """
    Generate an image based on the post topic and create a markdown draft.

    Args:
        prompt: The image generation prompt
        topic: The topic for the post

    Returns:
        dict with success status and file paths
    """
    try:
        # Get vault path from environment variable
        vault_path = os.getenv("VAULT_PATH", str(PROJECT_ROOT / "vault"))
        needs_action_dir = StdPath(vault_path) / "Needs_Action"

        # Create directories if they don't exist
        needs_action_dir.mkdir(parents=True, exist_ok=True)

        # Generate image filename
        img_filename = f"linkedin_post_{int(time.time())}.png"
        img_path = StdPath("generated_images") / img_filename
        img_path.parent.mkdir(parents=True, exist_ok=True)

        # Generate the image
        img_result = generate_image(prompt, str(img_path))

        if img_result["success"]:
            # Create markdown draft
            timestamp_str = datetime.now().strftime('%Y%m%d_%H%M%S')
            md_name = f"Post_{timestamp_str}.md"

            # Create markdown content with image reference
            markdown_result = create_markdown_draft(img_result, topic, md_name, str(needs_action_dir))

            # Send WhatsApp notification about draft ready
            try:
                alert_message = '🗞️ New Draft + Image ready for review, Ma\'am!'
                send_alert(alert_message)
            except Exception as e:
                logger.error(f"Error sending WhatsApp notification: {e}")

            logger.info(f"Image and draft created successfully: {img_result['path']}")
            return {
                "success": True,
                "image_path": img_result["path"],
                "markdown_path": markdown_result,
                "message": "Image and draft created successfully"
            }
        else:
            error_msg = img_result.get("error", "Unknown error during image generation")
            logger.error(f"Image generation failed: {error_msg}")
            return {
                "success": False,
                "error": error_msg
            }

    except Exception as e:
        logger.error(f"Exception in generate_image_tool: {str(e)}")
        return {
            "success": False,
            "error": str(e)
        }


def check_emails_tool() -> dict:
    """
    Check for urgent emails and save them to the vault.

    Returns:
        dict with email check results
    """
    try:
        logger.info("Checking for urgent emails")
        result = check_urgent_emails(max_results=10, save_to_vault=True)
        logger.info(f"Email check completed: {result}")
        return result
    except Exception as e:
        logger.error(f"Exception in check_emails_tool: {str(e)}")
        return {
            "success": False,
            "error": str(e)
        }


def post_to_socials_tool(content: str, image_path: str = None) -> dict:
    """
    Post content to LinkedIn, Facebook, and Twitter simultaneously.

    Args:
        content: The text content to post
        image_path: Optional image path to include with the post

    Returns:
        dict with posting results for each platform
    """
    results = {
        "linkedin": {"success": False, "error": None},
        "facebook": {"success": False, "error": None},
        "twitter": {"success": False, "error": None}
    }

    try:
        logger.info(f"Posting to social media: {content[:50]}...")
        
        # Check which platforms are available
        platforms = check_platform_availability()

        # Post to LinkedIn
        if platforms["linkedin"]:
            try:
                from main import LinkedInPoster
                linkedin_poster = LinkedInPoster()
                linkedin_result = linkedin_poster.post(content)

                if linkedin_result["success"]:
                    results["linkedin"]["success"] = True
                    results["linkedin"]["post_id"] = linkedin_result.get("post_id")
                else:
                    results["linkedin"]["error"] = linkedin_result.get("error", "Unknown error")
            except Exception as e:
                results["linkedin"]["error"] = str(e)
        else:
            results["linkedin"]["error"] = "LINKEDIN_ACCESS_TOKEN not configured"

        # Post to Facebook
        if platforms["facebook"]:
            try:
                facebook_result = post_to_facebook(content, image_path)
                if facebook_result["success"]:
                    results["facebook"]["success"] = True
                    results["facebook"]["post_id"] = facebook_result.get("post_id")
                else:
                    results["facebook"]["error"] = facebook_result.get("error", "Unknown error")
            except Exception as e:
                results["facebook"]["error"] = str(e)
        else:
            results["facebook"]["error"] = "Facebook credentials not configured"

        # Post to Twitter
        if platforms["twitter"]:
            try:
                twitter_result = post_to_twitter(content, image_path)
                if twitter_result["success"]:
                    results["twitter"]["success"] = True
                    results["twitter"]["post_id"] = twitter_result.get("post_id")
                else:
                    results["twitter"]["error"] = twitter_result.get("error", "Unknown error")
            except Exception as e:
                results["twitter"]["error"] = str(e)
        else:
            results["twitter"]["error"] = "Twitter credentials not configured"

        # Send WhatsApp notification about successful posting
        successful_platforms = []
        if results["linkedin"]["success"]:
            successful_platforms.append("LinkedIn")
        if results["facebook"]["success"]:
            successful_platforms.append("FB")
        if results["twitter"]["success"]:
            successful_platforms.append("Twitter")

        if successful_platforms:
            try:
                alert_message = f'✅ Post is live on {", ".join(successful_platforms)} with the generated image!'
                send_alert(alert_message)
            except Exception as e:
                logger.error(f"Error sending WhatsApp notification: {e}")

        logger.info(f"Social media posting completed. Success on: {successful_platforms}")
        return {
            "success": any(platform["success"] for platform in results.values()),
            "results": results,
            "message": f"Posted to {len([p for p in results.values() if p['success']])} platforms"
        }

    except Exception as e:
        logger.error(f"Exception in post_to_socials_tool: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "results": results
        }


def get_odoo_report_tool() -> dict:
    """
    Get Odoo report via WhatsApp connector.

    Returns:
        dict with report results
    """
    try:
        logger.info("Getting Odoo report")
        # Call the existing function in whatsapp_connector
        send_ai_report()
        logger.info("Odoo report sent successfully")
        return {
            "success": True,
            "message": "Odoo report sent successfully"
        }
    except Exception as e:
        logger.error(f"Exception in get_odoo_report_tool: {str(e)}")
        return {
            "success": False,
            "error": str(e)
        }


def post_to_facebook(content: str, image_path: str = None) -> dict:
    """
    Post content to Facebook.

    Args:
        content: The text content to post
        image_path: Optional image path to include with the post

    Returns:
        dict with success status and optional error
    """
    try:
        access_token = os.getenv("FACEBOOK_ACCESS_TOKEN")
        page_id = os.getenv("FACEBOOK_PAGE_ID")

        if not access_token or not page_id:
            return {
                "success": False,
                "error": "FACEBOOK_ACCESS_TOKEN or FACEBOOK_PAGE_ID not set in .env"
            }

        # If there's an image, upload it first
        media_id = None
        if image_path and os.path.exists(image_path):
            # Upload photo to Facebook
            photo_upload_url = f"https://graph.facebook.com/v18.0/{page_id}/photos"
            photo_payload = {
                'access_token': access_token,
                'caption': content,
                'published': False  # We'll attach it to the post later
            }

            with open(image_path, 'rb') as image_file:
                import requests
                files = {'source': image_file}
                photo_response = requests.post(photo_upload_url, data=photo_payload, files=files)

            if photo_response.status_code == 200:
                photo_data = photo_response.json()
                media_id = photo_data.get('id')

        # Create the post
        if media_id:
            # Post with attached photo
            post_url = f"https://graph.facebook.com/v18.0/{page_id}/feed"
            post_payload = {
                'access_token': access_token,
                'message': content,
                'attached_media[0][media_fbid]': media_id
            }
        else:
            # Post without photo
            post_url = f"https://graph.facebook.com/v18.0/{page_id}/feed"
            post_payload = {
                'access_token': access_token,
                'message': content
            }

        response = requests.post(post_url, data=post_payload)

        if response.status_code == 200:
            post_data = response.json()
            logger.info(f"Facebook post successful: {post_data.get('id')}")
            return {
                "success": True,
                "post_id": post_data.get("id"),
                "error": None
            }
        else:
            error_msg = f"Facebook API error: {response.status_code} - {response.text}"
            logger.error(error_msg)
            return {
                "success": False,
                "error": error_msg,
                "post_id": None
            }

    except Exception as e:
        logger.error(f"Exception in post_to_facebook: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "post_id": None
        }


def post_to_twitter(content: str, image_path: str = None) -> dict:
    """
    Post content to Twitter/X.

    Args:
        content: The text content to post
        image_path: Optional image path to include with the post

    Returns:
        dict with success status and optional error
    """
    try:
        import tweepy

        api_key = os.getenv("TWITTER_API_KEY")
        api_secret = os.getenv("TWITTER_API_SECRET")
        bearer_token = os.getenv("TWITTER_BEARER_TOKEN")
        access_token = os.getenv("TWITTER_ACCESS_TOKEN")
        access_token_secret = os.getenv("TWITTER_ACCESS_TOKEN_SECRET")

        if not all([api_key, api_secret, bearer_token, access_token, access_token_secret]):
            return {
                "success": False,
                "error": "Twitter credentials not fully set in .env"
            }

        # Initialize Twitter API client
        client = tweepy.Client(
            bearer_token=bearer_token,
            consumer_key=api_key,
            consumer_secret=api_secret,
            access_token=access_token,
            access_token_secret=access_token_secret
        )

        # Upload media if provided
        media_ids = []
        if image_path and os.path.exists(image_path):
            # Use the v1.1 API for media upload
            auth = tweepy.OAuthHandler(api_key, api_secret)
            auth.set_access_token(access_token, access_token_secret)
            api = tweepy.API(auth)

            try:
                media = api.media_upload(image_path)
                media_ids = [media.media_id]
            except Exception as media_error:
                logger.error(f"Error uploading media to Twitter: {media_error}")

        # Post tweet
        response = client.create_tweet(text=content, media_ids=media_ids if media_ids else None)

        logger.info(f"Twitter post successful: {response.data['id']}")
        return {
            "success": True,
            "post_id": response.data['id'],
            "error": None
        }

    except ImportError:
        return {
            "success": False,
            "error": "tweepy package not installed. Run: pip install tweepy",
            "post_id": None
        }
    except Exception as e:
        logger.error(f"Exception in post_to_twitter: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "post_id": None
        }


# Register tools for MCP
def register_tools():
    """
    Register all tools with the MCP system.
    """
    tools = {
        "generate_image": generate_image_tool,
        "check_emails": check_emails_tool,
        "post_to_socials": post_to_socials_tool,
        "get_odoo_report": get_odoo_report_tool
    }
    return tools


# Create Flask app
app = Flask(__name__)


@app.route('/execute', methods=['POST'])
def execute_tool():
    """Execute a registered tool."""
    if not authenticate_request():
        return jsonify({'error': 'Unauthorized'}), 401
    
    try:
        data = request.json
        if not data or 'function' not in data:
            return jsonify({'error': 'Missing function name'}), 400
        
        function_name = data['function']
        arguments = data.get('arguments', {})
        
        tools = register_tools()
        
        if function_name not in tools:
            return jsonify({'error': f'Function {function_name} not found'}), 404
        
        logger.info(f"Executing function: {function_name} with args: {arguments}")
        
        # Call the function with provided arguments
        result = tools[function_name](**arguments)
        
        logger.info(f"Function {function_name} completed with result: {result.get('success', 'unknown')}")
        return jsonify(result)
    
    except Exception as e:
        logger.error(f"Error executing tool: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/tools', methods=['GET'])
def list_tools():
    """List all available tools."""
    if not authenticate_request():
        return jsonify({'error': 'Unauthorized'}), 401
    
    tools = register_tools()
    tool_list = []
    
    for name, func in tools.items():
        # Get function docstring for description
        description = func.__doc__.strip().split('\n')[0] if func.__doc__ else "No description available"
        tool_list.append({
            'name': name,
            'description': description
        })
    
    return jsonify({'tools': tool_list})


@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    return jsonify({
        "status": "healthy",
        "service": "mcp_server",
        "timestamp": datetime.now().isoformat()
    }), 200


if __name__ == "__main__":
    logger.info("Starting MCP Server on port 8000")
    app.run(host='0.0.0.0', port=8000, debug=False)