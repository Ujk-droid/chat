import xmlrpc.client
import requests
from urllib.parse import urlparse

# Test the redirect issue
url = "https://aiagent21.odoo.com"
db = "aiagent21"
username = "03312436713aa@gmail.com"
password = "e056c7e15c3faf26b8eb30dbcca77f407ba1b306"

print("Testing direct XML-RPC call...")

try:
    # Create the proxy
    common_proxy = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/common")
    
    # Try to get version first (doesn't require authentication)
    print("Getting server version...")
    version_info = common_proxy.version()
    print(f"Server version: {version_info}")
    
    # Try to authenticate
    print("Attempting authentication...")
    uid = common_proxy.authenticate(db, username, password, {})
    if uid:
        print(f"Authenticated successfully with UID: {uid}")
    else:
        print("Authentication failed")
        
except xmlrpc.client.ProtocolError as e:
    print(f"Protocol error: {e}")
    print(f"Error code: {e.errcode}")
    print(f"Error message: {e.errmsg}")
    
    # Try to handle the redirect manually
    if e.errcode == 303:  # See Other redirect
        print("Handling redirect...")
        # Get the redirect location from headers
        if hasattr(e, 'headers'):
            location = e.headers.get('Location', e.headers.get('location'))
            if location:
                print(f"Redirect location: {location}")
                # Try to create a new proxy with the redirected URL
                parsed = urlparse(location)
                new_host = f"{parsed.hostname}:{parsed.port}" if parsed.port else parsed.hostname
                new_path = parsed.path
                print(f"New host: {new_host}, path: {new_path}")
                
                # Create new proxy with redirected location
                redirected_proxy = xmlrpc.client.ServerProxy(f"https://{new_host}{new_path}")
                try:
                    redirected_uid = redirected_proxy.authenticate(db, username, password, {})
                    if redirected_uid:
                        print(f"Authenticated via redirect with UID: {redirected_uid}")
                    else:
                        print("Authentication failed even after redirect")
                except Exception as redir_err:
                    print(f"Error after redirect: {redir_err}")
            else:
                print("No redirect location found in headers")
        else:
            print("No headers attribute in ProtocolError")
            
except Exception as e:
    print(f"General error: {e}")