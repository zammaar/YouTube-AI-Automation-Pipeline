#!/bin/bash

# YouTube Automation Pipeline - Setup Script
# This script sets up the automation environment and cron jobs

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if running as root
if [[ $EUID -eq 0 ]]; then
   print_error "This script should not be run as root"
   exit 1
fi

# Get the directory where the script is located
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

print_status "Setting up YouTube Automation Pipeline in: $PROJECT_DIR"

# Check if Python 3.8+ is installed
print_status "Checking Python version..."
if command -v python3 &> /dev/null; then
    PYTHON_VERSION=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
    PYTHON_MAJOR=$(echo $PYTHON_VERSION | cut -d. -f1)
    PYTHON_MINOR=$(echo $PYTHON_VERSION | cut -d. -f2)
    
    if [ "$PYTHON_MAJOR" -eq 3 ] && [ "$PYTHON_MINOR" -ge 8 ]; then
        print_success "Python $PYTHON_VERSION found"
    else
        print_error "Python 3.8+ is required. Found: $PYTHON_VERSION"
        exit 1
    fi
else
    print_error "Python 3 is not installed"
    exit 1
fi

# Check if pip is installed
print_status "Checking pip..."
if command -v pip3 &> /dev/null; then
    print_success "pip3 found"
else
    print_error "pip3 is not installed"
    exit 1
fi

# Create virtual environment
print_status "Creating virtual environment..."
cd "$PROJECT_DIR"

if [ ! -d "venv" ]; then
    python3 -m venv venv
    print_success "Virtual environment created"
else
    print_warning "Virtual environment already exists"
fi

# Activate virtual environment
print_status "Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
print_status "Upgrading pip..."
pip install --upgrade pip

# Install requirements
print_status "Installing Python dependencies..."
if [ -f "requirements.txt" ]; then
    pip install -r requirements.txt
    print_success "Dependencies installed"
else
    print_error "requirements.txt not found"
    exit 1
fi

# Create necessary directories
print_status "Creating project directories..."
mkdir -p data/{topics,scripts,voiceovers,videos,thumbnails,analytics,uploads}
mkdir -p logs
mkdir -p config
mkdir -p backups
mkdir -p temp

print_success "Directories created"

# Copy environment template
print_status "Setting up environment configuration..."
if [ ! -f ".env" ]; then
    if [ -f "config.env.example" ]; then
        cp config.env.example .env
        print_success "Environment file created from template"
        print_warning "Please edit .env file with your API keys and configuration"
    else
        print_warning "config.env.example not found, creating basic .env file"
        cat > .env << EOF
# YouTube API Configuration
YOUTUBE_API_KEY=your_youtube_api_key_here
YOUTUBE_CLIENT_ID=your_youtube_client_id_here
YOUTUBE_CLIENT_SECRET=your_youtube_client_secret_here

# OpenAI API Configuration
OPENAI_API_KEY=your_openai_api_key_here

# ElevenLabs API Configuration
ELEVENLABS_API_KEY=your_elevenlabs_api_key_here

# Automation Configuration
AUTOMATION_ENABLED=true
DAILY_VIDEOS=1
AUTO_UPLOAD=false
QUALITY_CHECK=true
EOF
    fi
else
    print_warning ".env file already exists"
fi

# Make main script executable
print_status "Making scripts executable..."
chmod +x main.py
chmod +x scripts/*.sh

# Test the installation
print_status "Testing installation..."
if python main.py --status; then
    print_success "Installation test passed"
else
    print_warning "Installation test failed - this is expected if API keys are not configured"
fi

# Setup cron job
print_status "Setting up automation..."
read -p "Do you want to set up daily automation? (y/n): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    # Get the full path to the Python executable in the virtual environment
    PYTHON_PATH="$PROJECT_DIR/venv/bin/python"
    MAIN_SCRIPT="$PROJECT_DIR/main.py"
    
    # Create cron job entry
    CRON_ENTRY="0 7 * * * cd $PROJECT_DIR && $PYTHON_PATH $MAIN_SCRIPT --daily >> $PROJECT_DIR/logs/cron.log 2>&1"
    
    # Add to crontab
    (crontab -l 2>/dev/null; echo "$CRON_ENTRY") | crontab -
    
    print_success "Daily automation cron job added (runs at 7:00 AM daily)"
    print_status "Cron job: $CRON_ENTRY"
else
    print_warning "Daily automation not set up"
fi

# Create systemd service (optional)
read -p "Do you want to create a systemd service for better process management? (y/n): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    SERVICE_FILE="/tmp/youtube-automation.service"
    
    cat > "$SERVICE_FILE" << EOF
[Unit]
Description=YouTube Automation Pipeline
After=network.target

[Service]
Type=simple
User=$USER
WorkingDirectory=$PROJECT_DIR
Environment=PATH=$PROJECT_DIR/venv/bin
ExecStart=$PROJECT_DIR/venv/bin/python $PROJECT_DIR/main.py --daily
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF
    
    print_status "Systemd service file created at: $SERVICE_FILE"
    print_warning "To install the service, run:"
    echo "  sudo cp $SERVICE_FILE /etc/systemd/system/"
    echo "  sudo systemctl daemon-reload"
    echo "  sudo systemctl enable youtube-automation"
    echo "  sudo systemctl start youtube-automation"
fi

# Final instructions
print_success "Setup completed successfully!"
echo
echo "Next steps:"
echo "1. Edit the .env file with your API keys:"
echo "   - YouTube Data API key"
echo "   - OpenAI API key"
echo "   - ElevenLabs API key"
echo "   - Other service API keys as needed"
echo
echo "2. Test the pipeline:"
echo "   python main.py --status"
echo "   python main.py --validate"
echo
echo "3. Run a test video creation:"
echo "   python main.py --videos 1"
echo
echo "4. Check logs:"
echo "   tail -f logs/youtube_automation.log"
echo
echo "5. For daily automation, the cron job will run at 7:00 AM"
echo "   Check cron logs: tail -f logs/cron.log"
echo
print_success "YouTube Automation Pipeline is ready to use!"
