#!/bin/bash

###############################################################################
#                         AutoClippingBot Setup Script                        #
###############################################################################
# This script automates the initial system setup for AutoClippingBot
# Run with: bash setup.sh
###############################################################################

set -e  # Exit on error

echo "========================================="
echo "  AutoClippingBot Setup Script"
echo "========================================="
echo ""

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Helper functions
print_success() {
    echo -e "${GREEN}✓${NC} $1"
}

print_error() {
    echo -e "${RED}✗${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}!${NC} $1"
}

print_info() {
    echo -e "→ $1"
}

# Check if running on Linux
if [[ "$OSTYPE" != "linux-gnu"* ]]; then
    print_error "This script is designed for Linux systems only"
    exit 1
fi

print_info "Checking system requirements..."

# Check for required commands
MISSING_DEPS=()

command -v python3 >/dev/null 2>&1 || MISSING_DEPS+=("python3")
command -v pip3 >/dev/null 2>&1 || MISSING_DEPS+=("python3-pip")
command -v git >/dev/null 2>&1 || MISSING_DEPS+=("git")

if [ ${#MISSING_DEPS[@]} -ne 0 ]; then
    print_warning "Missing dependencies: ${MISSING_DEPS[*]}"
    print_info "Installing dependencies..."

    if command -v apt-get >/dev/null 2>&1; then
        sudo apt-get update
        sudo apt-get install -y python3 python3-pip python3-venv git wget curl
    elif command -v yum >/dev/null 2>&1; then
        sudo yum install -y python3 python3-pip git wget curl
    else
        print_error "Could not detect package manager. Please install manually: ${MISSING_DEPS[*]}"
        exit 1
    fi
fi

print_success "System dependencies check complete"

# Check Python version
PYTHON_VERSION=$(python3 --version | cut -d' ' -f2 | cut -d'.' -f1,2)
REQUIRED_VERSION="3.8"

if (( $(echo "$PYTHON_VERSION < $REQUIRED_VERSION" | bc -l) )); then
    print_error "Python $REQUIRED_VERSION or higher is required (found $PYTHON_VERSION)"
    exit 1
fi

print_success "Python version: $PYTHON_VERSION"

# Install yt-dlp
print_info "Checking for yt-dlp..."
if ! command -v yt-dlp >/dev/null 2>&1; then
    print_info "Installing yt-dlp..."
    sudo wget https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp -O /usr/local/bin/yt-dlp
    sudo chmod a+rx /usr/local/bin/yt-dlp
    print_success "yt-dlp installed"
else
    YT_DLP_VERSION=$(yt-dlp --version)
    print_success "yt-dlp already installed (version: $YT_DLP_VERSION)"
fi

# Install ffmpeg
print_info "Checking for ffmpeg..."
if ! command -v ffmpeg >/dev/null 2>&1; then
    print_info "Installing ffmpeg..."
    if command -v apt-get >/dev/null 2>&1; then
        sudo apt-get install -y ffmpeg
    elif command -v yum >/dev/null 2>&1; then
        sudo yum install -y ffmpeg
    fi
    print_success "ffmpeg installed"
else
    FFMPEG_VERSION=$(ffmpeg -version | head -n1 | cut -d' ' -f3)
    print_success "ffmpeg already installed (version: $FFMPEG_VERSION)"
fi

# Setup Python virtual environment
print_info "Setting up Python virtual environment..."
if [ ! -d "venv" ]; then
    python3 -m venv venv
    print_success "Virtual environment created"
else
    print_success "Virtual environment already exists"
fi

# Activate virtual environment and install dependencies
print_info "Installing Python dependencies..."
source venv/bin/activate
pip install --upgrade pip > /dev/null
pip install -r requirements.txt
print_success "Python dependencies installed"

# Create .env file if it doesn't exist
if [ ! -f ".env" ]; then
    print_info "Creating .env file from template..."
    cp .env.example .env
    print_success ".env file created"
    print_warning "Please edit .env and add your credentials!"
else
    print_success ".env file already exists"
fi

# Create necessary directories
print_info "Creating data directories..."
mkdir -p data/temp
mkdir -p logs
touch data/temp/.gitkeep
touch logs/.gitkeep
print_success "Directories created"

# Summary
echo ""
echo "========================================="
echo "  Setup Complete!"
echo "========================================="
echo ""
echo "Next steps:"
echo ""
echo "1. Configure Telegram Bot:"
echo "   - Create bot with @BotFather"
echo "   - Get your chat ID"
echo "   - Edit .env file with bot token and chat ID"
echo ""
echo "2. Setup YouTube API:"
echo "   - Create Google Cloud project"
echo "   - Enable YouTube Data API v3"
echo "   - Download client_secrets.json to this directory"
echo ""
echo "3. Add your intro video:"
echo "   - Place intro.mp4 in data/ directory"
echo "   - Ensure it matches Twitch VOD specs (see SETUP_GUIDE.md)"
echo ""
echo "4. First run:"
echo "   source venv/bin/activate"
echo "   python3 main.py"
echo ""
echo "5. Setup as service (optional):"
echo "   See SETUP_GUIDE.md for systemd service setup"
echo ""
echo "For detailed instructions, see SETUP_GUIDE.md"
echo ""
