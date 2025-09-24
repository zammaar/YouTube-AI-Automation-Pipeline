"""
Configuration Manager for YouTube Automation Pipeline
Handles loading and managing configuration settings from various sources.
"""

import os
import json
import yaml
from typing import Dict, Any, Optional
from pathlib import Path
from dotenv import load_dotenv
from loguru import logger


class ConfigManager:
    """Manages configuration settings for the YouTube automation pipeline."""
    
    def __init__(self, config_path: str = "config/settings.json"):
        """Initialize the configuration manager.
        
        Args:
            config_path: Path to the main configuration file
        """
        self.config_path = Path(config_path)
        self.config = {}
        self.env_vars = {}
        
        # Load environment variables
        self._load_env_vars()
        
        # Load configuration files
        self._load_config()
        
        logger.info("Configuration manager initialized")
    
    def _load_env_vars(self) -> None:
        """Load environment variables from .env file and system."""
        # Try to load from .env file
        env_file = Path(".env")
        if env_file.exists():
            load_dotenv(env_file)
            logger.info("Loaded environment variables from .env file")
        
        # Load critical environment variables
        self.env_vars = {
            "YOUTUBE_API_KEY": os.getenv("YOUTUBE_API_KEY"),
            "YOUTUBE_CLIENT_ID": os.getenv("YOUTUBE_CLIENT_ID"),
            "YOUTUBE_CLIENT_SECRET": os.getenv("YOUTUBE_CLIENT_SECRET"),
            "OPENAI_API_KEY": os.getenv("OPENAI_API_KEY"),
            "ELEVENLABS_API_KEY": os.getenv("ELEVENLABS_API_KEY"),
            "PICTORY_API_KEY": os.getenv("PICTORY_API_KEY"),
            "INVIDEO_API_KEY": os.getenv("INVIDEO_API_KEY"),
            "MIDJOURNEY_API_KEY": os.getenv("MIDJOURNEY_API_KEY"),
            "STABLE_DIFFUSION_API_KEY": os.getenv("STABLE_DIFFUSION_API_KEY"),
            "DATABASE_URL": os.getenv("DATABASE_URL", "sqlite:///youtube_automation.db"),
            "STORAGE_TYPE": os.getenv("STORAGE_TYPE", "local"),
            "AWS_ACCESS_KEY_ID": os.getenv("AWS_ACCESS_KEY_ID"),
            "AWS_SECRET_ACCESS_KEY": os.getenv("AWS_SECRET_ACCESS_KEY"),
            "AWS_S3_BUCKET": os.getenv("AWS_S3_BUCKET"),
            "GOOGLE_CLOUD_PROJECT_ID": os.getenv("GOOGLE_CLOUD_PROJECT_ID"),
            "GOOGLE_CLOUD_BUCKET": os.getenv("GOOGLE_CLOUD_BUCKET"),
            "AUTOMATION_ENABLED": os.getenv("AUTOMATION_ENABLED", "true").lower() == "true",
            "DAILY_VIDEOS": int(os.getenv("DAILY_VIDEOS", "1")),
            "BACKUP_VIDEOS": int(os.getenv("BACKUP_VIDEOS", "3")),
            "QUALITY_CHECK": os.getenv("QUALITY_CHECK", "true").lower() == "true",
            "HUMAN_REVIEW": os.getenv("HUMAN_REVIEW", "true").lower() == "true",
            "AUTO_UPLOAD": os.getenv("AUTO_UPLOAD", "false").lower() == "true",
            "TIMEZONE": os.getenv("TIMEZONE", "UTC"),
            "OPTIMAL_TIMES": os.getenv("OPTIMAL_TIMES", "18:00,19:00,20:00").split(","),
            "BUFFER_TIME": int(os.getenv("BUFFER_TIME", "30")),
            "CONTENT_NICHE": os.getenv("CONTENT_NICHE", "self-improvement"),
            "TARGET_AUDIENCE": os.getenv("TARGET_AUDIENCE", "adults 25-45"),
            "VIDEO_LENGTH": os.getenv("VIDEO_LENGTH", "8-12 minutes"),
            "UPLOAD_SCHEDULE": os.getenv("UPLOAD_SCHEDULE", "daily_6pm"),
            "LANGUAGE": os.getenv("LANGUAGE", "en-US"),
            "CHANNEL_NAME": os.getenv("CHANNEL_NAME", "Your Channel Name"),
            "LOGO_URL": os.getenv("LOGO_URL", "assets/logo.png"),
            "COLOR_SCHEME": os.getenv("COLOR_SCHEME", "#FF0000,#00FF00,#0000FF").split(","),
            "FONT_FAMILY": os.getenv("FONT_FAMILY", "Arial"),
            "LOG_LEVEL": os.getenv("LOG_LEVEL", "INFO"),
            "LOG_FILE": os.getenv("LOG_FILE", "logs/youtube_automation.log"),
            "LOG_ROTATION": os.getenv("LOG_ROTATION", "1 week"),
            "LOG_RETENTION": os.getenv("LOG_RETENTION", "1 month"),
        }
    
    def _load_config(self) -> None:
        """Load configuration from JSON file."""
        try:
            if self.config_path.exists():
                with open(self.config_path, 'r') as f:
                    self.config = json.load(f)
                logger.info(f"Loaded configuration from {self.config_path}")
            else:
                logger.warning(f"Configuration file {self.config_path} not found, using defaults")
                self.config = self._get_default_config()
        except Exception as e:
            logger.error(f"Error loading configuration: {e}")
            self.config = self._get_default_config()
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration settings."""
        return {
            "youtube": {
                "api_key": "",
                "client_id": "",
                "client_secret": "",
                "quota_limit": 10000,
                "upload_quota": 6
            },
            "openai": {
                "api_key": "",
                "model": "gpt-4",
                "temperature": 0.7,
                "max_tokens": 2000
            },
            "elevenlabs": {
                "api_key": "",
                "voice_id": "",
                "model": "eleven_multilingual_v2",
                "stability": 0.5,
                "similarity_boost": 0.5
            },
            "content": {
                "niche": "self-improvement",
                "target_audience": "adults 25-45",
                "video_length": "8-12 minutes",
                "upload_schedule": "daily_6pm",
                "language": "en-US"
            },
            "automation": {
                "daily_videos": 1,
                "backup_videos": 3,
                "quality_check": True,
                "human_review": True,
                "auto_upload": False
            }
        }
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get a configuration value.
        
        Args:
            key: Configuration key (supports dot notation like 'youtube.api_key')
            default: Default value if key not found
            
        Returns:
            Configuration value or default
        """
        try:
            # Check environment variables first
            if key.upper() in self.env_vars:
                return self.env_vars[key.upper()]
            
            # Check configuration file
            keys = key.split('.')
            value = self.config
            for k in keys:
                value = value[k]
            return value
        except (KeyError, TypeError):
            return default
    
    def get_youtube_config(self) -> Dict[str, Any]:
        """Get YouTube API configuration."""
        return {
            "api_key": self.get("YOUTUBE_API_KEY") or self.get("youtube.api_key"),
            "client_id": self.get("YOUTUBE_CLIENT_ID") or self.get("youtube.client_id"),
            "client_secret": self.get("YOUTUBE_CLIENT_SECRET") or self.get("youtube.client_secret"),
            "quota_limit": self.get("youtube.quota_limit", 10000),
            "upload_quota": self.get("youtube.upload_quota", 6)
        }
    
    def get_openai_config(self) -> Dict[str, Any]:
        """Get OpenAI API configuration."""
        return {
            "api_key": self.get("OPENAI_API_KEY") or self.get("openai.api_key"),
            "model": self.get("openai.model", "gpt-4"),
            "temperature": self.get("openai.temperature", 0.7),
            "max_tokens": self.get("openai.max_tokens", 2000)
        }
    
    def get_elevenlabs_config(self) -> Dict[str, Any]:
        """Get ElevenLabs API configuration."""
        return {
            "api_key": self.get("ELEVENLABS_API_KEY") or self.get("elevenlabs.api_key"),
            "voice_id": self.get("ELEVENLABS_VOICE_ID") or self.get("elevenlabs.voice_id"),
            "model": self.get("elevenlabs.model", "eleven_multilingual_v2"),
            "stability": self.get("elevenlabs.stability", 0.5),
            "similarity_boost": self.get("elevenlabs.similarity_boost", 0.5)
        }
    
    def get_content_config(self) -> Dict[str, Any]:
        """Get content configuration."""
        return {
            "niche": self.get("CONTENT_NICHE") or self.get("content.niche", "self-improvement"),
            "target_audience": self.get("TARGET_AUDIENCE") or self.get("content.target_audience", "adults 25-45"),
            "video_length": self.get("VIDEO_LENGTH") or self.get("content.video_length", "8-12 minutes"),
            "upload_schedule": self.get("UPLOAD_SCHEDULE") or self.get("content.upload_schedule", "daily_6pm"),
            "language": self.get("LANGUAGE") or self.get("content.language", "en-US")
        }
    
    def get_automation_config(self) -> Dict[str, Any]:
        """Get automation configuration."""
        return {
            "enabled": self.get("AUTOMATION_ENABLED", True),
            "daily_videos": self.get("DAILY_VIDEOS") or self.get("automation.daily_videos", 1),
            "backup_videos": self.get("BACKUP_VIDEOS") or self.get("automation.backup_videos", 3),
            "quality_check": self.get("QUALITY_CHECK") or self.get("automation.quality_check", True),
            "human_review": self.get("HUMAN_REVIEW") or self.get("automation.human_review", True),
            "auto_upload": self.get("AUTO_UPLOAD") or self.get("automation.auto_upload", False)
        }
    
    def get_branding_config(self) -> Dict[str, Any]:
        """Get branding configuration."""
        return {
            "channel_name": self.get("CHANNEL_NAME") or self.get("branding.channel_name", "Your Channel Name"),
            "logo_url": self.get("LOGO_URL") or self.get("branding.logo_url", "assets/logo.png"),
            "color_scheme": self.get("COLOR_SCHEME") or self.get("branding.color_scheme", ["#FF0000", "#00FF00", "#0000FF"]),
            "font_family": self.get("FONT_FAMILY") or self.get("branding.font_family", "Arial")
        }
    
    def validate_config(self) -> bool:
        """Validate that all required configuration is present.
        
        Returns:
            True if configuration is valid, False otherwise
        """
        required_keys = [
            "YOUTUBE_API_KEY",
            "OPENAI_API_KEY",
            "ELEVENLABS_API_KEY"
        ]
        
        missing_keys = []
        for key in required_keys:
            if not self.get(key):
                missing_keys.append(key)
        
        if missing_keys:
            logger.error(f"Missing required configuration keys: {missing_keys}")
            return False
        
        logger.info("Configuration validation passed")
        return True
    
    def save_config(self) -> None:
        """Save current configuration to file."""
        try:
            self.config_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.config_path, 'w') as f:
                json.dump(self.config, f, indent=2)
            logger.info(f"Configuration saved to {self.config_path}")
        except Exception as e:
            logger.error(f"Error saving configuration: {e}")
    
    def update_config(self, key: str, value: Any) -> None:
        """Update a configuration value.
        
        Args:
            key: Configuration key (supports dot notation)
            value: New value
        """
        keys = key.split('.')
        config = self.config
        
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]
        
        config[keys[-1]] = value
        logger.info(f"Updated configuration: {key} = {value}")


# Global configuration instance
config = ConfigManager()
