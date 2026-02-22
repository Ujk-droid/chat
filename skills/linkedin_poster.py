"""
LinkedIn Poster Skill
Using Playwright to automate LinkedIn posting with session cookies
"""
import os
import json
import time
from playwright.sync_api import sync_playwright
from pathlib import Path
import tempfile


def get_chrome_user_data_path():
    """
    Get the path to Chrome's user data directory based on the OS
    """
    import platform
    system = platform.system()
    
    if system == "Windows":
        return os.path.expanduser("~\\AppData\\Local\\Google\\Chrome\\User Data")
    elif system == "Darwin":  # macOS
        return os.path.expanduser("~/Library/Application Support/Google/Chrome")
    else:  # Linux and others
        return os.path.expanduser("~/.config/google-chrome")


def post_linkedin_content(content: str, image_url: str = None):
    """
    Post content to LinkedIn using Playwright with session cookies
    
    Args:
        content (str): The text content to post
        image_url (str, optional): URL of image to attach to the post
    
    Returns:
        dict: Result of the posting operation
    """
    try:
        # Get Chrome user data path
        chrome_user_data_path = get_chrome_user_data_path()
        
        # Initialize Playwright
        with sync_playwright() as p:
            # Launch browser in headless mode with Chrome user data
            browser = p.chromium.launch(
                headless=True,
                args=[
                    f"--user-data-dir={chrome_user_data_path}",
                    "--profile-directory=Default",
                    "--no-sandbox",
                    "--disable-dev-shm-usage",
                    "--disable-blink-features=AutomationControlled"
                ]
            )
            
            # Create a new context with default settings
            context = browser.new_context(
                viewport={'width': 1920, 'height': 1080},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            )
            
            # Create a new page
            page = context.new_page()
            
            # Navigate to LinkedIn
            page.goto("https://www.linkedin.com/feed/", wait_until="networkidle")
            
            # Check if we're logged in by checking for the presence of the post textbox
            try:
                # Wait for the post textbox to appear
                post_box = page.wait_for_selector("textarea[aria-label='What do you want to talk about?']", timeout=10000)
                
                # If we get here, we're logged in
                print("Successfully logged in to LinkedIn")
                
                # Fill the post content
                post_box.fill(content)
                
                # If there's an image to upload
                if image_url:
                    # Click the image upload button
                    image_button = page.locator("button[aria-label='Add a photo/image']")
                    if image_button.count() > 0:
                        image_button.click()
                        
                        # Wait for the file dialog and handle it
                        with page.expect_file_chooser() as fc_info:
                            # Download the image to a temporary file
                            import requests
                            response = requests.get(image_url)
                            temp_file_path = Path(tempfile.mktemp(suffix='.jpg'))
                            with open(temp_file_path, 'wb') as f:
                                f.write(response.content)
                            
                            # Select the downloaded file
                            file_chooser = fc_info.value
                            file_chooser.set_files(str(temp_file_path))
                            
                            # Clean up the temporary file
                            temp_file_path.unlink()
                
                # Wait a bit for the image to upload if present
                if image_url:
                    page.wait_for_timeout(3000)
                
                # Find and click the post button
                post_button = page.locator("button[aria-label='Post']")
                if post_button.count() > 0:
                    post_button.click()
                
                # Wait for the post to be submitted
                page.wait_for_timeout(5000)
                
                print("Successfully posted to LinkedIn")
                return {
                    "success": True,
                    "message": "Successfully posted to LinkedIn",
                    "post_url": page.url
                }
                
            except Exception as e:
                print(f"Not logged in or error occurred: {str(e)}")
                return {
                    "success": False,
                    "message": f"Failed to post to LinkedIn: {str(e)}"
                }
            
            finally:
                # Close the browser
                browser.close()
                
    except Exception as e:
        print(f"Error in LinkedIn posting: {str(e)}")
        return {
            "success": False,
            "message": f"Error in LinkedIn posting: {str(e)}"
        }


def post_linkedin_via_api(content: str, image_url: str = None):
    """
    Alternative method to post to LinkedIn using the API endpoint
    This function makes a request to the existing API endpoint
    """
    import requests
    
    try:
        # Prepare the payload
        payload = {
            "content": content,
            "image_url": image_url
        }
        
        # Make request to the existing API endpoint
        response = requests.post(
            "http://127.0.0.1:8000/api/social/post-linkedin",
            json=payload,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 200:
            result = response.json()
            return {
                "success": True,
                "message": "Successfully posted to LinkedIn via API",
                "data": result
            }
        else:
            return {
                "success": False,
                "message": f"Failed to post to LinkedIn via API. Status: {response.status_code}",
                "error": response.text
            }
            
    except Exception as e:
        return {
            "success": False,
            "message": f"Error posting to LinkedIn via API: {str(e)}"
        }


# Example usage function
def example_usage():
    """
    Example of how to use the LinkedIn poster
    """
    content = "Just implemented a new AI automation system that streamlines business operations! #AI #Automation #Innovation"
    image_url = "https://example.com/image.jpg"  # Replace with actual image URL
    
    # Try posting via API first (recommended method)
    result = post_linkedin_via_api(content, image_url)
    print(json.dumps(result, indent=2))
    
    # If API method fails, you could fall back to the Playwright method
    # result = post_linkedin_content(content, image_url)


if __name__ == "__main__":
    example_usage()