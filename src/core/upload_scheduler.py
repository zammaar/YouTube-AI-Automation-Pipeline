"""
Upload Scheduler Module
Handles YouTube video upload, scheduling, and metadata management.
"""

import os
import json
import time
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List
from pathlib import Path
from loguru import logger

from .config_manager import config
from ..apis.youtube_api import YouTubeAPI


class UploadScheduler:
    """Handles YouTube video upload and scheduling."""
    
    def __init__(self):
        """Initialize upload scheduler."""
        self.youtube_api = YouTubeAPI()
        self.content_config = config.get_content_config()
        self.branding_config = config.get_branding_config()
        self.automation_config = config.get_automation_config()
        
        # Create uploads directory for tracking
        self.uploads_dir = Path("data/uploads")
        self.uploads_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info("Upload scheduler initialized")
    
    def upload_video(self, 
                    video_path: str,
                    thumbnail_path: str,
                    metadata: Dict[str, Any],
                    schedule_time: Optional[datetime] = None,
                    privacy_status: str = "private") -> Dict[str, Any]:
        """Upload a video to YouTube with metadata and scheduling.
        
        Args:
            video_path: Path to video file
            thumbnail_path: Path to thumbnail file
            metadata: Video metadata
            schedule_time: Optional scheduled publish time
            privacy_status: Privacy status (private, public, unlisted)
            
        Returns:
            Upload result dictionary
        """
        try:
            if not self.youtube_api.is_authenticated():
                logger.error("YouTube API not authenticated")
                return {"success": False, "error": "YouTube API not authenticated"}
            
            logger.info(f"Uploading video: {metadata.get('title', 'Unknown')}")
            
            # Prepare upload metadata
            upload_metadata = self._prepare_upload_metadata(metadata, schedule_time, privacy_status)
            
            # Upload the video
            video_id = self.youtube_api.upload_video(
                video_file=video_path,
                title=upload_metadata["title"],
                description=upload_metadata["description"],
                tags=upload_metadata["tags"],
                category_id=upload_metadata["category_id"],
                privacy_status=privacy_status,
                publish_at=schedule_time
            )
            
            if not video_id:
                logger.error("Failed to upload video")
                return {"success": False, "error": "Video upload failed"}
            
            # Set custom thumbnail
            thumbnail_success = False
            if thumbnail_path and os.path.exists(thumbnail_path):
                thumbnail_success = self.youtube_api.set_thumbnail(video_id, thumbnail_path)
                if thumbnail_success:
                    logger.info(f"Custom thumbnail set for video {video_id}")
                else:
                    logger.warning(f"Failed to set custom thumbnail for video {video_id}")
            
            # Save upload record
            upload_record = self._create_upload_record(
                video_id, video_path, thumbnail_path, metadata, upload_metadata, schedule_time
            )
            
            result = {
                "success": True,
                "video_id": video_id,
                "title": upload_metadata["title"],
                "privacy_status": privacy_status,
                "scheduled_time": schedule_time.isoformat() if schedule_time else None,
                "thumbnail_set": thumbnail_success,
                "upload_record": upload_record
            }
            
            logger.info(f"Video uploaded successfully: {video_id}")
            return result
            
        except Exception as e:
            logger.error(f"Error uploading video: {e}")
            return {"success": False, "error": str(e)}
    
    def _prepare_upload_metadata(self, 
                                metadata: Dict[str, Any], 
                                schedule_time: Optional[datetime],
                                privacy_status: str) -> Dict[str, Any]:
        """Prepare metadata for YouTube upload."""
        try:
            # Get title and description
            title = metadata.get("title", "Untitled Video")
            description = metadata.get("description", "")
            
            # Ensure title is within YouTube limits
            if len(title) > 100:
                title = title[:97] + "..."
            
            # Enhance description with channel branding
            channel_name = self.branding_config.get("channel_name", "")
            niche = self.content_config.get("niche", "")
            
            enhanced_description = self._enhance_description(description, channel_name, niche, metadata)
            
            # Prepare tags
            tags = metadata.get("keywords", [])
            tags = self._optimize_tags(tags, title, niche)
            
            # Determine category
            category_id = self._determine_category(niche, title)
            
            upload_metadata = {
                "title": title,
                "description": enhanced_description,
                "tags": tags,
                "category_id": category_id,
                "privacy_status": privacy_status
            }
            
            # Add scheduling information if provided
            if schedule_time:
                upload_metadata["publish_at"] = schedule_time.isoformat()
            
            return upload_metadata
            
        except Exception as e:
            logger.error(f"Error preparing upload metadata: {e}")
            return {
                "title": metadata.get("title", "Untitled Video"),
                "description": metadata.get("description", ""),
                "tags": metadata.get("keywords", []),
                "category_id": "22",  # People & Blogs
                "privacy_status": privacy_status
            }
    
    def _enhance_description(self, 
                           description: str, 
                           channel_name: str, 
                           niche: str, 
                           metadata: Dict[str, Any]) -> str:
        """Enhance video description with additional information."""
        try:
            enhanced_parts = []
            
            # Add main description
            if description:
                enhanced_parts.append(description)
            
            # Add timestamps if available
            if "files" in metadata and "audio" in metadata["files"]:
                duration = metadata["files"]["audio"].get("duration_seconds", 0)
                if duration > 0:
                    enhanced_parts.append(f"\n⏱️ Video Length: {int(duration // 60)}:{int(duration % 60):02d}")
            
            # Add channel branding
            if channel_name:
                enhanced_parts.append(f"\n🎬 {channel_name}")
            
            # Add niche-specific information
            if niche:
                enhanced_parts.append(f"📚 {niche.title()} Content")
            
            # Add call-to-action
            enhanced_parts.extend([
                "\n👍 If you found this helpful, please:",
                "• Hit the like button",
                "• Subscribe for more content",
                "• Turn on notifications",
                "• Leave a comment below"
            ])
            
            # Add related topics
            keywords = metadata.get("keywords", [])
            if keywords:
                enhanced_parts.append(f"\n🔍 Related topics: {', '.join(keywords[:5])}")
            
            # Add hashtags
            if keywords:
                hashtags = [f"#{keyword.replace(' ', '')}" for keyword in keywords[:3]]
                enhanced_parts.append(f"\n{', '.join(hashtags)}")
            
            return "\n".join(enhanced_parts)
            
        except Exception as e:
            logger.error(f"Error enhancing description: {e}")
            return description
    
    def _optimize_tags(self, tags: List[str], title: str, niche: str) -> List[str]:
        """Optimize tags for YouTube SEO."""
        try:
            # Start with existing tags
            optimized_tags = tags.copy() if tags else []
            
            # Add niche-specific tags
            if niche:
                optimized_tags.append(niche)
                optimized_tags.append(f"{niche} tips")
                optimized_tags.append(f"{niche} guide")
            
            # Extract keywords from title
            title_words = title.lower().split()
            for word in title_words:
                if len(word) > 3 and word not in optimized_tags:
                    optimized_tags.append(word)
            
            # Add common YouTube tags
            common_tags = ["tutorial", "guide", "tips", "how to", "learn", "education"]
            for tag in common_tags:
                if tag not in optimized_tags:
                    optimized_tags.append(tag)
            
            # Remove duplicates and limit to YouTube's limit (500 characters total)
            unique_tags = list(dict.fromkeys(optimized_tags))  # Preserve order while removing duplicates
            
            # Limit tags to fit YouTube's character limit
            final_tags = []
            total_length = 0
            
            for tag in unique_tags:
                tag_length = len(tag) + 1  # +1 for comma
                if total_length + tag_length <= 500:
                    final_tags.append(tag)
                    total_length += tag_length
                else:
                    break
            
            return final_tags[:15]  # YouTube allows up to 15 tags
            
        except Exception as e:
            logger.error(f"Error optimizing tags: {e}")
            return tags[:15] if tags else []
    
    def _determine_category(self, niche: str, title: str) -> str:
        """Determine YouTube category based on content."""
        try:
            # YouTube category mapping
            category_mapping = {
                "self-improvement": "26",  # Howto & Style
                "education": "27",  # Education
                "business": "25",  # News & Politics
                "technology": "28",  # Science & Technology
                "health": "26",  # Howto & Style
                "fitness": "26",  # Howto & Style
                "cooking": "26",  # Howto & Style
                "travel": "19",  # Travel & Events
                "entertainment": "24",  # Entertainment
                "gaming": "20",  # Gaming
                "music": "10",  # Music
                "sports": "17",  # Sports
                "news": "25",  # News & Politics
                "comedy": "23",  # Comedy
                "lifestyle": "22"  # People & Blogs
            }
            
            # Check niche first
            if niche.lower() in category_mapping:
                return category_mapping[niche.lower()]
            
            # Check title keywords
            title_lower = title.lower()
            for keyword, category in category_mapping.items():
                if keyword in title_lower:
                    return category
            
            # Default to People & Blogs
            return "22"
            
        except Exception as e:
            logger.error(f"Error determining category: {e}")
            return "22"  # People & Blogs
    
    def _create_upload_record(self, 
                             video_id: str,
                             video_path: str,
                             thumbnail_path: str,
                             metadata: Dict[str, Any],
                             upload_metadata: Dict[str, Any],
                             schedule_time: Optional[datetime]) -> Dict[str, Any]:
        """Create a record of the upload for tracking."""
        try:
            upload_record = {
                "video_id": video_id,
                "uploaded_at": datetime.now().isoformat(),
                "scheduled_time": schedule_time.isoformat() if schedule_time else None,
                "privacy_status": upload_metadata["privacy_status"],
                "title": upload_metadata["title"],
                "description": upload_metadata["description"],
                "tags": upload_metadata["tags"],
                "category_id": upload_metadata["category_id"],
                "files": {
                    "video_path": video_path,
                    "thumbnail_path": thumbnail_path
                },
                "metadata": metadata,
                "status": "uploaded"
            }
            
            # Save upload record to file
            record_filename = f"upload_{video_id}_{int(time.time())}.json"
            record_path = self.uploads_dir / record_filename
            
            with open(record_path, 'w') as f:
                json.dump(upload_record, f, indent=2)
            
            logger.info(f"Upload record saved: {record_path}")
            return upload_record
            
        except Exception as e:
            logger.error(f"Error creating upload record: {e}")
            return {}
    
    def schedule_optimal_upload_time(self, video_metadata: Dict[str, Any]) -> Optional[datetime]:
        """Determine optimal upload time based on analytics and preferences."""
        try:
            # Get optimal times from configuration
            optimal_times = self.content_config.get("optimal_times", ["18:00", "19:00", "20:00"])
            timezone = self.content_config.get("timezone", "UTC")
            
            # For now, use the first optimal time for today
            # In a real implementation, you would analyze audience data
            optimal_time_str = optimal_times[0] if optimal_times else "18:00"
            
            # Parse time
            hour, minute = map(int, optimal_time_str.split(':'))
            
            # Calculate next occurrence of this time
            now = datetime.now()
            scheduled_time = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
            
            # If the time has already passed today, schedule for tomorrow
            if scheduled_time <= now:
                scheduled_time += timedelta(days=1)
            
            logger.info(f"Optimal upload time calculated: {scheduled_time}")
            return scheduled_time
            
        except Exception as e:
            logger.error(f"Error calculating optimal upload time: {e}")
            return None
    
    def batch_upload_videos(self, videos_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Upload multiple videos in batch with scheduling.
        
        Args:
            videos_data: List of video data dictionaries
            
        Returns:
            List of upload results
        """
        results = []
        
        for i, video_data in enumerate(videos_data, 1):
            video_path = video_data.get("video_path")
            thumbnail_path = video_data.get("thumbnail_path")
            metadata = video_data.get("metadata", {})
            
            if not video_path or not os.path.exists(video_path):
                logger.error(f"Invalid video path for item {i}")
                results.append({"success": False, "error": "Invalid video path"})
                continue
            
            # Calculate schedule time (stagger uploads)
            schedule_time = None
            if self.automation_config.get("auto_upload", False):
                base_time = self.schedule_optimal_upload_time(metadata)
                if base_time:
                    # Stagger uploads by 1 hour
                    schedule_time = base_time + timedelta(hours=i-1)
            
            # Upload the video
            logger.info(f"Uploading video {i}/{len(videos_data)}: {metadata.get('title', 'Unknown')}")
            
            result = self.upload_video(
                video_path=video_path,
                thumbnail_path=thumbnail_path,
                metadata=metadata,
                schedule_time=schedule_time,
                privacy_status="private"  # Start as private for review
            )
            
            results.append(result)
            
            # Add delay between uploads to avoid rate limiting
            if i < len(videos_data):
                time.sleep(10)
        
        successful = sum(1 for result in results if result.get("success", False))
        logger.info(f"Batch upload completed: {successful}/{len(videos_data)} successful")
        
        return results
    
    def get_upload_history(self, days: int = 30) -> List[Dict[str, Any]]:
        """Get upload history for the last N days.
        
        Args:
            days: Number of days to look back
            
        Returns:
            List of upload records
        """
        try:
            import time
            
            cutoff_time = time.time() - (days * 24 * 60 * 60)
            upload_records = []
            
            for record_file in self.uploads_dir.glob("upload_*.json"):
                if record_file.stat().st_mtime > cutoff_time:
                    try:
                        with open(record_file, 'r') as f:
                            record = json.load(f)
                        upload_records.append(record)
                    except Exception as e:
                        logger.error(f"Error reading upload record {record_file}: {e}")
            
            # Sort by upload time
            upload_records.sort(key=lambda x: x.get("uploaded_at", ""), reverse=True)
            
            logger.info(f"Retrieved {len(upload_records)} upload records from the last {days} days")
            return upload_records
            
        except Exception as e:
            logger.error(f"Error getting upload history: {e}")
            return []
    
    def get_upload_statistics(self) -> Dict[str, Any]:
        """Get statistics about uploads."""
        try:
            upload_records = self.get_upload_history(days=365)  # Last year
            
            if not upload_records:
                return {
                    "total_uploads": 0,
                    "successful_uploads": 0,
                    "failed_uploads": 0,
                    "scheduled_uploads": 0,
                    "immediate_uploads": 0
                }
            
            stats = {
                "total_uploads": len(upload_records),
                "successful_uploads": sum(1 for record in upload_records if record.get("status") == "uploaded"),
                "failed_uploads": sum(1 for record in upload_records if record.get("status") == "failed"),
                "scheduled_uploads": sum(1 for record in upload_records if record.get("scheduled_time")),
                "immediate_uploads": sum(1 for record in upload_records if not record.get("scheduled_time")),
                "privacy_breakdown": {},
                "category_breakdown": {}
            }
            
            # Privacy status breakdown
            for record in upload_records:
                privacy = record.get("privacy_status", "unknown")
                stats["privacy_breakdown"][privacy] = stats["privacy_breakdown"].get(privacy, 0) + 1
            
            # Category breakdown
            for record in upload_records:
                category = record.get("category_id", "unknown")
                stats["category_breakdown"][category] = stats["category_breakdown"].get(category, 0) + 1
            
            logger.info("Retrieved upload statistics")
            return stats
            
        except Exception as e:
            logger.error(f"Error getting upload statistics: {e}")
            return {}
    
    def is_available(self) -> bool:
        """Check if upload scheduler is available.
        
        Returns:
            True if available, False otherwise
        """
        return self.youtube_api.is_authenticated()
