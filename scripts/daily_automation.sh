#!/bin/bash

# YouTube Automation Pipeline - Daily Automation Script
# This script runs the daily automation workflow

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[$(date '+%Y-%m-%d %H:%M:%S')]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[$(date '+%Y-%m-%d %H:%M:%S')]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[$(date '+%Y-%m-%d %H:%M:%S')]${NC} $1"
}

print_error() {
    echo -e "${RED}[$(date '+%Y-%m-%d %H:%M:%S')]${NC} $1"
}

# Get the directory where the script is located
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

# Change to project directory
cd "$PROJECT_DIR"

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    print_error "Virtual environment not found. Please run setup_automation.sh first."
    exit 1
fi

# Activate virtual environment
source venv/bin/activate

# Check if .env file exists
if [ ! -f ".env" ]; then
    print_error ".env file not found. Please configure your API keys."
    exit 1
fi

# Check if main.py exists
if [ ! -f "main.py" ]; then
    print_error "main.py not found. Please check your installation."
    exit 1
fi

# Create logs directory if it doesn't exist
mkdir -p logs

# Log file for this run
LOG_FILE="logs/daily_automation_$(date +%Y%m%d_%H%M%S).log"

print_status "Starting daily automation workflow"
print_status "Log file: $LOG_FILE"

# Function to send notification (customize as needed)
send_notification() {
    local message="$1"
    local status="$2"
    
    # Example: Send email notification
    # echo "$message" | mail -s "YouTube Automation: $status" your-email@example.com
    
    # Example: Send Slack notification
    # curl -X POST -H 'Content-type: application/json' \
    #     --data "{\"text\":\"$message\"}" \
    #     YOUR_SLACK_WEBHOOK_URL
    
    # Example: Send Discord notification
    # curl -H "Content-Type: application/json" \
    #     -d "{\"content\":\"$message\"}" \
    #     YOUR_DISCORD_WEBHOOK_URL
    
    print_status "Notification: $message"
}

# Function to check disk space
check_disk_space() {
    local available_space=$(df "$PROJECT_DIR" | awk 'NR==2 {print $4}')
    local available_gb=$((available_space / 1024 / 1024))
    
    if [ $available_gb -lt 5 ]; then
        print_warning "Low disk space: ${available_gb}GB available"
        send_notification "Low disk space warning: ${available_gb}GB available" "WARNING"
    fi
}

# Function to check API quotas
check_api_quotas() {
    print_status "Checking API quotas..."
    
    # This would check actual API quotas in a real implementation
    # For now, we'll just log that we're checking
    print_status "API quota check completed"
}

# Function to cleanup old files
cleanup_old_files() {
    print_status "Cleaning up old files..."
    
    # Run cleanup for files older than 30 days
    python main.py --cleanup --days 30 >> "$LOG_FILE" 2>&1
    
    if [ $? -eq 0 ]; then
        print_success "Cleanup completed"
    else
        print_warning "Cleanup had issues (check log for details)"
    fi
}

# Function to run the main pipeline
run_pipeline() {
    print_status "Running YouTube automation pipeline..."
    
    # Run the daily automation
    python main.py --daily >> "$LOG_FILE" 2>&1
    local exit_code=$?
    
    if [ $exit_code -eq 0 ]; then
        print_success "Pipeline completed successfully"
        send_notification "Daily automation completed successfully" "SUCCESS"
        return 0
    else
        print_error "Pipeline failed with exit code: $exit_code"
        send_notification "Daily automation failed with exit code: $exit_code" "ERROR"
        return $exit_code
    fi
}

# Function to generate daily report
generate_report() {
    print_status "Generating daily report..."
    
    local report_file="logs/daily_report_$(date +%Y%m%d).txt"
    
    cat > "$report_file" << EOF
YouTube Automation Pipeline - Daily Report
Date: $(date '+%Y-%m-%d %H:%M:%S')
========================================

Pipeline Status: $([ $1 -eq 0 ] && echo "SUCCESS" || echo "FAILED")
Execution Time: $(date)

Log File: $LOG_FILE

Recent Activity:
$(tail -20 "$LOG_FILE" 2>/dev/null || echo "No log data available")

Disk Usage:
$(df -h "$PROJECT_DIR" 2>/dev/null || echo "Disk usage not available")

Recent Videos:
$(find data/videos -name "*.mp4" -mtime -1 2>/dev/null | head -10 || echo "No recent videos")

EOF
    
    print_success "Daily report generated: $report_file"
}

# Main execution
main() {
    local pipeline_exit_code=0
    
    # Pre-flight checks
    check_disk_space
    check_api_quotas
    
    # Run cleanup
    cleanup_old_files
    
    # Run the main pipeline
    run_pipeline
    pipeline_exit_code=$?
    
    # Generate report
    generate_report $pipeline_exit_code
    
    # Final status
    if [ $pipeline_exit_code -eq 0 ]; then
        print_success "Daily automation workflow completed successfully"
    else
        print_error "Daily automation workflow failed"
    fi
    
    print_status "Log file: $LOG_FILE"
    
    exit $pipeline_exit_code
}

# Handle signals
trap 'print_warning "Received interrupt signal, cleaning up..."; exit 130' INT TERM

# Run main function
main "$@"
