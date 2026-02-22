#!/bin/bash

# Oracle Cloud Ubuntu Setup Script for AI Employee System
# This script installs Docker, Docker Compose, and sets up the AI Employee system

set -e  # Exit on any error

echo "========================================="
echo "AI Employee System - Oracle Cloud Setup"
echo "========================================="

# Update system packages
echo "Updating system packages..."
sudo apt update && sudo apt upgrade -y

# Install prerequisites
echo "Installing prerequisites..."
sudo apt install -y \
    apt-transport-https \
    ca-certificates \
    curl \
    gnupg \
    lsb-release \
    software-properties-common

# Add Docker's official GPG key
echo "Adding Docker's official GPG key..."
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /usr/share/keyrings/docker-archive-keyring.gpg

# Add Docker repository
echo "Adding Docker repository..."
echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/docker-archive-keyring.gpg] https://download.docker.com/linux/ubuntu \
  $(lsb_release -cs) stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

# Update packages again
sudo apt update

# Install Docker Engine
echo "Installing Docker Engine..."
sudo apt install -y docker-ce docker-ce-cli containerd.io

# Start and enable Docker
sudo systemctl start docker
sudo systemctl enable docker

# Add current user to docker group
sudo usermod -aG docker $USER

# Install Docker Compose v2 (plugin)
echo "Installing Docker Compose..."
DOCKER_CONFIG=${DOCKER_CONFIG:-$HOME/.docker}
mkdir -p $DOCKER_CONFIG/cli-plugins
curl -SL https://github.com/docker/compose/releases/latest/download/docker-compose-linux-x86_64 -o $DOCKER_CONFIG/cli-plugins/docker-compose
chmod +x $DOCKER_CONFIG/cli-plugins/docker-compose

# Verify installations
echo "Verifying installations..."
docker --version
docker compose version

# Clone or copy the AI Employee system (assuming it's already in the current directory)
echo "Setting up AI Employee system..."

# Create necessary directories
mkdir -p logs vault generated_images

# Create a basic .env file if it doesn't exist
if [ ! -f .env ]; then
    echo "Creating sample .env file..."
    cat > .env << EOF
# Oracle Cloud Production Environment Variables
ODOO_URL=
ODOO_DB=
ODOO_USERNAME=
ODOO_PASSWORD=
VAULT_PATH=./vault
OPENAI_API_KEY=
HUGGINGFACE_API_KEY=
HF_MODEL_ID=
IMAGE_WIDTH=1024
IMAGE_HEIGHT=1024
GMAIL_USER=
GMAIL_PASS=
GMAIL_CLIENT_SECRET=
GMAIL_CLIENT_ID=
LINKEDIN_CLIENT_ID=
LINKEDIN_PERSON_ID=
LINKEDIN_CLIENT_SECRET=
LINKEDIN_REDIRECT_URI=
LINKEDIN_ACCESS_TOKEN=
TWILIO_ACCOUNT_SID=
TWILIO_AUTH_TOKEN=
TWILIO_WHATSAPP_NUMBER=
CEO_PHONE_NUMBER=
DRY_RUN=false
CLAUDE_CODE_SKILLS_DIR=
RALPH_MAX_ITERATIONS=10
CLAUDE_CODE_CMD=
TWITTER_API_KEY=
TWITTER_API_SECRET=
TWITTER_BEARER_TOKEN=
TWITTER_ACCESS_TOKEN=
TWITTER_ACCESS_TOKEN_SECRET=
FB_APP_ID=
FB_APP_SECRET=
FACEBOOK_ACCESS_TOKEN=
FACEBOOK_PAGE_ID=
FLASK_SECRET_KEY=$(openssl rand -hex 32)
API_KEY=$(openssl rand -hex 32)
TWILIO_WEBHOOK_TOKEN=$(openssl rand -hex 32)
MCP_SERVER_URL=http://localhost:8000
EOF
    echo "Sample .env file created. Please update it with your actual credentials."
fi

# Create nginx configuration for production
echo "Creating nginx configuration..."
sudo apt install -y nginx

# Create nginx config
sudo tee /etc/nginx/sites-available/ai-employee << EOF
server {
    listen 80;
    server_name _;

    location / {
        proxy_pass http://localhost:8080;
        proxy_http_version 1.1;
        proxy_set_header Upgrade \$http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
        proxy_cache_bypass \$http_upgrade;
    }

    location /whatsapp {
        proxy_pass http://localhost:5000/whatsapp;
        proxy_http_version 1.1;
        proxy_set_header Upgrade \$http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
        proxy_cache_bypass \$http_upgrade;
    }

    location /health {
        proxy_pass http://localhost:9000/health;
        proxy_http_version 1.1;
        proxy_set_header Upgrade \$http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
        proxy_cache_bypass \$http_upgrade;
    }
}
EOF

# Enable the site
sudo ln -sf /etc/nginx/sites-available/ai-employee /etc/nginx/sites-enabled/
sudo rm -f /etc/nginx/sites-enabled/default

# Test nginx configuration
sudo nginx -t

# Restart nginx
sudo systemctl restart nginx

# Build and start the services
echo "Building and starting AI Employee services..."
docker compose up -d --build

# Wait a moment for services to start
sleep 10

# Check if services are running
echo "Checking service status..."
docker compose ps

# Display important information
echo "========================================="
echo "Setup Complete!"
echo "========================================="
echo "Services are now running:"
echo "- Main Application: http://$(curl -s ifconfig.me)"
echo "- WhatsApp Webhook: http://$(curl -s ifconfig.me)/whatsapp"
echo "- Health Check: http://$(curl -s ifconfig.me)/health"
echo ""
echo "To view logs: docker compose logs -f"
echo "To stop services: docker compose down"
echo "To restart services: docker compose restart"
echo ""
echo "IMPORTANT: Update your .env file with actual credentials and restart:"
echo "1. Edit the .env file with your actual API keys and credentials"
echo "2. Run: docker compose down && docker compose up -d"
echo "========================================="

# Instructions for firewall (if UFW is available)
if command -v ufw &> /dev/null; then
    echo "Setting up firewall rules..."
    sudo ufw allow OpenSSH
    sudo ufw allow 'Nginx Full'
    sudo ufw --force enable
    echo "Firewall enabled. SSH and HTTP/HTTPS traffic allowed."
fi

echo "Setup script completed successfully!"