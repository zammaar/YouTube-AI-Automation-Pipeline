# 🎬 YouTube Automation Pipeline - Usage Guide

## 🚀 Quick Start

### 1. Initial Setup

```bash
# Clone or navigate to the project directory
cd YouTubeAUtomation

# Run the setup script
./scripts/setup_automation.sh
```

### 2. Configure API Keys

Edit the `.env` file with your API keys:

```bash
nano .env
```

Required API keys:

- `YOUTUBE_API_KEY` - YouTube Data API v3
- `OPENAI_API_KEY` - OpenAI API for script generation
- `ELEVENLABS_API_KEY` - ElevenLabs API for voice synthesis

### 3. Test the Installation

```bash
# Check pipeline status
python main.py --status

# Validate configuration
python main.py --validate
```

### 4. Create Your First Video

```bash
# Create 1 video (without uploading)
python main.py --videos 1

# Create 1 video and upload to YouTube
python main.py --videos 1 --upload
```

## 📋 Command Line Options

### Main Commands

```bash
# Run daily automation (uses config settings)
python main.py --daily

# Create specific number of videos
python main.py --videos 3

# Create videos and upload them
python main.py --videos 2 --upload

# Skip quality checks
python main.py --videos 1 --no-quality-check
```

### Utility Commands

```bash
# Check pipeline status
python main.py --status

# Validate configuration
python main.py --validate

# Clean up old files (older than 30 days)
python main.py --cleanup

# Clean up files older than 7 days
python main.py --cleanup --days 7

# Enable verbose logging
python main.py --videos 1 --verbose
```

## 🔧 Configuration

### Environment Variables (.env file)

```bash
# YouTube API Configuration
YOUTUBE_API_KEY=your_youtube_api_key_here
YOUTUBE_CLIENT_ID=your_youtube_client_id_here
YOUTUBE_CLIENT_SECRET=your_youtube_client_secret_here

# OpenAI API Configuration
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_MODEL=gpt-4
OPENAI_TEMPERATURE=0.7

# ElevenLabs API Configuration
ELEVENLABS_API_KEY=your_elevenlabs_api_key_here
ELEVENLABS_VOICE_ID=your_voice_id_here

# Content Configuration
CONTENT_NICHE=self-improvement
TARGET_AUDIENCE=adults 25-45
VIDEO_LENGTH=8-12 minutes
LANGUAGE=en-US

# Automation Configuration
AUTOMATION_ENABLED=true
DAILY_VIDEOS=1
AUTO_UPLOAD=false
QUALITY_CHECK=true
HUMAN_REVIEW=true

# Scheduling Configuration
TIMEZONE=UTC
OPTIMAL_TIMES=18:00,19:00,20:00
```

### Settings File (config/settings.json)

The system also uses a JSON configuration file for more detailed settings:

- API configurations
- Content preferences
- Branding settings
- Quality thresholds
- Automation parameters

## 🔄 Daily Automation

### Setup Daily Automation

The setup script can configure daily automation via cron:

```bash
./scripts/setup_automation.sh
# Choose 'y' when prompted for daily automation
```

### Manual Daily Run

```bash
# Run daily automation manually
python main.py --daily

# Or use the daily automation script
./scripts/daily_automation.sh
```

### Cron Job

The daily automation runs at 7:00 AM by default:

```bash
# View current cron jobs
crontab -l

# Edit cron jobs
crontab -e
```

## 📊 Monitoring and Logs

### Log Files

- `logs/youtube_automation.log` - Main application log
- `logs/cron.log` - Cron job execution log
- `logs/daily_automation_YYYYMMDD_HHMMSS.log` - Daily automation logs
- `logs/pipeline_results_YYYYMMDD_HHMMSS.json` - Pipeline execution results

### View Logs

```bash
# View main log
tail -f logs/youtube_automation.log

# View recent pipeline results
ls -la logs/pipeline_results_*.json

# View daily automation logs
ls -la logs/daily_automation_*.log
```

### Check Status

```bash
# Check pipeline status
python main.py --status

# Check recent uploads
ls -la data/uploads/

# Check generated content
ls -la data/videos/
ls -la data/thumbnails/
```

## 🎯 Pipeline Stages

### 1. Topic Research

- Scrapes YouTube trending videos
- Analyzes search trends
- Generates topic ideas using AI
- Output: `data/topics/topics_YYYYMMDD_HHMMSS.json`

### 2. Script Generation

- Uses OpenAI to create engaging scripts
- Optimizes for SEO and engagement
- Structures content with hooks, intro, main content, conclusion, outro
- Output: `data/scripts/YYYYMMDD_script_*.json`

### 3. Voice Synthesis

- Converts scripts to natural-sounding audio
- Uses ElevenLabs API for high-quality voice synthesis
- Output: `data/voiceovers/voiceover_*.mp3`

### 4. Video Assembly

- Combines audio with visuals
- Generates thumbnails
- Creates final video files
- Output: `data/videos/video_*.mp4`, `data/thumbnails/thumbnail_*.jpg`

### 5. Upload & Scheduling

- Uploads videos to YouTube
- Sets metadata, tags, and descriptions
- Schedules optimal publish times
- Output: `data/uploads/upload_*.json`

### 6. Analytics & Optimization

- Tracks video performance
- Analyzes engagement metrics
- Generates optimization recommendations
- Output: `data/analytics/analytics_*.json`

## 🛠️ Troubleshooting

### Common Issues

#### 1. API Key Errors

```bash
# Check if API keys are set
python main.py --validate

# Test individual components
python -c "from src.core.config_manager import config; print(config.get('OPENAI_API_KEY'))"
```

#### 2. Permission Errors

```bash
# Fix file permissions
chmod +x main.py
chmod +x scripts/*.sh

# Fix directory permissions
chmod -R 755 data/
chmod -R 755 logs/
```

#### 3. Missing Dependencies

```bash
# Reinstall dependencies
source venv/bin/activate
pip install -r requirements.txt
```

#### 4. Disk Space Issues

```bash
# Check disk space
df -h

# Clean up old files
python main.py --cleanup --days 7
```

### Debug Mode

```bash
# Run with verbose logging
python main.py --videos 1 --verbose

# Check specific component
python -c "from src.core.pipeline_orchestrator import PipelineOrchestrator; p = PipelineOrchestrator(); print(p.get_pipeline_status())"
```

## 📈 Performance Optimization

### Resource Management

- Monitor disk space usage
- Clean up old files regularly
- Use appropriate video quality settings
- Optimize API usage to avoid rate limits

### Quality Control

- Enable quality checks for production
- Review generated content before uploading
- Monitor analytics for performance insights
- Adjust content strategy based on data

### Scaling

- Increase `DAILY_VIDEOS` for more content
- Use multiple API keys for higher quotas
- Implement parallel processing for batch operations
- Consider cloud deployment for reliability

## 🔒 Security Best Practices

### API Key Security

- Never commit API keys to version control
- Use environment variables for sensitive data
- Rotate API keys regularly
- Monitor API usage for anomalies

### File Security

- Set appropriate file permissions
- Regularly backup important data
- Monitor log files for security issues
- Use secure storage for sensitive files

## 📞 Support

### Getting Help

1. Check the logs for error messages
2. Validate your configuration
3. Test individual components
4. Review the documentation
5. Check API quotas and limits

### Useful Commands

```bash
# Full system check
python main.py --status --validate

# Test pipeline without uploading
python main.py --videos 1

# Check recent activity
tail -20 logs/youtube_automation.log

# View system resources
df -h && free -h
```

---

**Happy Automating! 🎬✨**

For more detailed information, refer to the main README.md file.
