"""
Odoo to Social Media Skill
==========================
Fetches latest products from Odoo and generates LinkedIn posts using OpenAI.
"""

import os
import sys
from datetime import datetime
from dotenv import load_dotenv
from openai import OpenAI

# Load environment variables
load_dotenv()

# Add the project root to the path so we can import modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from odoo_connector import OdooConnector


def generate_linkedin_posts_for_products():
    """
    Fetches latest products from Odoo and generates LinkedIn posts using OpenAI.
    """
    # Initialize OpenAI client
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("Error: OPENAI_API_KEY not found in environment variables.")
        return False
    
    client = OpenAI(api_key=api_key)
    
    # Connect to Odoo
    connector = OdooConnector()
    if not connector.authenticate():
        print("Error: Could not authenticate with Odoo.")
        return False
    
    # Fetch latest products
    products = connector.get_products(limit=10)
    
    if not products:
        print("No products found in Odoo.")
        return False
    
    print(f"Fetched {len(products)} products from Odoo.")
    
    # Create directory if it doesn't exist
    social_dir = os.path.join(os.path.dirname(__file__), '..', 'vault', 'Needs_Action', 'Social')
    os.makedirs(social_dir, exist_ok=True)
    
    # Generate LinkedIn posts for each product
    for i, product in enumerate(products[:3]):  # Limit to first 3 products
        product_name = product.get('name', 'Unnamed Product')
        product_code = product.get('default_code', 'N/A')
        list_price = product.get('list_price', 0)
        product_type = product.get('type', 'N/A')
        
        # Prepare prompt for OpenAI
        prompt = f"""
Write 3 creative LinkedIn posts about the following product:

Product Name: {product_name}
Product Code: {product_code}
Price: ${list_price}
Type: {product_type}

Each post should be engaging, professional, and approximately 100-150 words.
Focus on the benefits and value proposition of the product.
Include relevant hashtags like #Business #Innovation #Products #Growth.
"""
        
        try:
            response = client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": "You are a creative marketing expert who writes engaging LinkedIn posts."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=1000
            )
            
            # Save the generated posts to a file
            filename = f"linkedin_posts_{product_name.replace(' ', '_').replace('/', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
            filepath = os.path.join(social_dir, filename)
            
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(f"""---
created: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
product_name: {product_name}
product_code: {product_code}
status: pending_review
---

# LinkedIn Posts for {product_name}

{response.choices[0].message.content}

---
Generated on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
""")
            
            print(f"Generated LinkedIn posts for '{product_name}' and saved to {filepath}")
            
        except Exception as e:
            print(f"Error generating LinkedIn post for {product_name}: {e}")
            continue
    
    return True


if __name__ == "__main__":
    print("Generating LinkedIn posts for Odoo products...")
    success = generate_linkedin_posts_for_products()
    if success:
        print("LinkedIn posts generation completed successfully!")
    else:
        print("LinkedIn posts generation failed.")