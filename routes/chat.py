from flask import Blueprint, request, jsonify, session
import os
import openai
import requests
from datetime import datetime
import logging

# Configure logging
logger = logging.getLogger(__name__)

# Create blueprint for chat routes
chat_bp = Blueprint('chat', __name__)

# Get API keys from environment
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
MCP_SERVER_URL = os.getenv('MCP_SERVER_URL', 'http://localhost:8000')

# Configure OpenAI
if OPENAI_API_KEY:
    openai.api_key = OPENAI_API_KEY
else:
    logger.warning("OPENAI_API_KEY not found in environment variables")


class ChatSession:
    """Simple in-memory chat session management."""

    def __init__(self):
        self.sessions = {}

    def get_or_create_session(self, session_id):
        if session_id not in self.sessions:
            self.sessions[session_id] = []
        return self.sessions[session_id]

    def add_message(self, session_id, role, content):
        session = self.get_or_create_session(session_id)
        session.append({
            'role': role,
            'content': content,
            'timestamp': datetime.now().isoformat()
        })
        # Keep only last 50 messages to prevent memory issues
        if len(session) > 50:
            session.pop(0)
        return session


chat_sessions = ChatSession()


def authenticate_request():
    """Authenticate API requests using API key."""
    api_key = request.headers.get('X-API-Key') or request.args.get('api_key')
    expected_api_key = os.getenv('API_KEY')

    if not expected_api_key or api_key != expected_api_key:
        return False
    return True


@chat_bp.route('/', methods=['POST'])
def chat():
    """Handle chat messages."""
    if not authenticate_request():
        return jsonify({'error': 'Unauthorized'}), 401

    try:
        data = request.json
        user_message = data.get('message', '').strip()

        if not user_message:
            return jsonify({'error': 'Empty message'}), 400

        # Get session ID from request or create new one
        session_id = data.get('session_id', 'default')

        # Add user message to session
        chat_sessions.add_message(session_id, 'user', user_message)

        # Process the message (this could be enhanced with your AI logic)
        bot_response = process_user_message(user_message)

        # Add bot response to session
        chat_sessions.add_message(session_id, 'assistant', bot_response)

        return jsonify({
            'response': bot_response,
            'session_id': session_id,
            'timestamp': datetime.now().isoformat()
        })

    except Exception as e:
        logger.error(f"Chat error: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


def process_user_message(message):
    """Process user message and return AI response."""
    try:
        # Check if the message is a command for MCP tools
        if message.startswith('/'):
            return handle_mcp_command(message)

        # Otherwise, use OpenAI for general conversation
        if OPENAI_API_KEY:
            response = openai.ChatCompletion.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "You are an AI assistant helping with business automation. You can use special commands starting with / to perform actions like generating images, checking emails, posting to social media, and getting Odoo reports."},
                    {"role": "user", "content": message}
                ],
                max_tokens=500,
                temperature=0.7
            )
            return response.choices[0].message.content.strip()
        else:
            # Fallback response if no OpenAI key
            return f"I received your message: '{message}'. To enable AI responses, please configure your OPENAI_API_KEY in the environment variables."

    except Exception as e:
        logger.error(f"Error processing message: {str(e)}")
        return f"Sorry, I encountered an error processing your message: {str(e)}"


def handle_mcp_command(command):
    """Handle MCP commands."""
    try:
        # Parse command
        parts = command.split(' ', 1)
        cmd = parts[0].lower()
        args = parts[1] if len(parts) > 1 else ""

        # Map commands to MCP functions
        if cmd == '/generate_image':
            # Extract prompt and topic from arguments
            prompt_parts = args.split('|')
            prompt = prompt_parts[0].strip() if prompt_parts else "AI Employee Post"
            topic = prompt_parts[1].strip() if len(prompt_parts) > 1 else "AI Employee Post"

            payload = {
                "function": "generate_image",
                "arguments": {
                    "prompt": prompt,
                    "topic": topic
                }
            }

            response = requests.post(f"{MCP_SERVER_URL}/execute", json=payload)
            if response.status_code == 200:
                result = response.json()
                return f"Image generated: {result.get('image_path', 'N/A')}. Draft created: {result.get('markdown_path', 'N/A')}"
            else:
                return f"Error calling MCP: {response.text}"

        elif cmd == '/check_emails':
            payload = {
                "function": "check_emails",
                "arguments": {}
            }

            response = requests.post(f"{MCP_SERVER_URL}/execute", json=payload)
            if response.status_code == 200:
                result = response.json()
                return f"Email check result: {result}"
            else:
                return f"Error calling MCP: {response.text}"

        elif cmd == '/post_to_socials':
            # Extract content and optional image path
            content_parts = args.split('|')
            content = content_parts[0].strip() if content_parts else "Default post content"
            image_path = content_parts[1].strip() if len(content_parts) > 1 else None

            payload = {
                "function": "post_to_socials",
                "arguments": {
                    "content": content,
                    "image_path": image_path
                }
            }

            response = requests.post(f"{MCP_SERVER_URL}/execute", json=payload)
            if response.status_code == 200:
                result = response.json()
                return f"Social post result: {result}"
            else:
                return f"Error calling MCP: {response.text}"

        elif cmd == '/get_odoo_report':
            payload = {
                "function": "get_odoo_report",
                "arguments": {}
            }

            response = requests.post(f"{MCP_SERVER_URL}/execute", json=payload)
            if response.status_code == 200:
                result = response.json()
                return f"Odoo report result: {result}"
            else:
                return f"Error calling MCP: {response.text}"

        else:
            return f"Unknown command: {cmd}. Available commands: /generate_image, /check_emails, /post_to_socials, /get_odoo_report"

    except Exception as e:
        logger.error(f"Error handling MCP command: {str(e)}")
        return f"Error handling command: {str(e)}"


@chat_bp.route('/history/<session_id>', methods=['GET'])
def get_history(session_id):
    """Get chat history for a session."""
    if not authenticate_request():
        return jsonify({'error': 'Unauthorized'}), 401

    session = chat_sessions.get_or_create_session(session_id)
    return jsonify({'history': session})