"""
Video Assembler Module
Orchestrates the complete video assembly process including thumbnail generation and video creation.
"""

import os
import time
from datetime import datetime
from typing import Dict, Any, Optional, List
from pathlib import Path
from loguru import logger

from .config_manager import config
from ..apis.video_generation_api import VideoGenerationAPI
from ..apis.openai_api import VideoScript
from ..core.voice_synthesizer import VoiceSynthesizer


class VideoAssembler:
    """Handles complete video assembly process."""
    
    def __init__(self):
        """Initialize video assembler."""
        self.video_api = VideoGenerationAPI()
        self.voice_synthesizer = VoiceSynthesizer()
        self.content_config = config.get_content_config()
        self.branding_config = config.get_branding_config()
        
        # Create directories
        self.videos_dir = Path("data/videos")
        self.thumbnails_dir = Path("data/thumbnails")
        self.videos_dir.mkdir(parents=True, exist_ok=True)
        self.thumbnails_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info("Video assembler initialized")
    
    def assemble_video(self, 
                      script: VideoScript, 
                      audio_path: str,
                      output_filename: Optional[str] = None) -> Dict[str, Any]:
        """Assemble a complete video from script and audio.
        
        Args:
            script: Video script
            audio_path: Path to audio file
            output_filename: Optional output filename
            
        Returns:
            Dictionary with assembly results
        """
        try:
            logger.info(f"Assembling video for script: {script.title}")
            
            # Generate filename if not provided
            if not output_filename:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                safe_title = "".join(c for c in script.title if c.isalnum() or c in (' ', '-', '_')).rstrip()
                safe_title = safe_title.replace(' ', '_')[:30]
                output_filename = f"video_{safe_title}_{timestamp}"
            
            # Step 1: Generate thumbnail
            logger.info("Generating thumbnail...")
            thumbnail_path = self._generate_thumbnail(script, output_filename)
            
            if not thumbnail_path:
                logger.error("Failed to generate thumbnail")
                return {"success": False, "error": "Thumbnail generation failed"}
            
            # Step 2: Generate video
            logger.info("Generating video...")
            video_path = self._generate_video(script, audio_path, thumbnail_path, output_filename)
            
            if not video_path:
                logger.error("Failed to generate video")
                return {"success": False, "error": "Video generation failed"}
            
            # Step 3: Validate outputs
            logger.info("Validating outputs...")
            validation_results = self._validate_outputs(video_path, thumbnail_path, audio_path)
            
            # Step 4: Create metadata
            metadata = self._create_video_metadata(script, video_path, thumbnail_path, audio_path)
            
            result = {
                "success": True,
                "video_path": video_path,
                "thumbnail_path": thumbnail_path,
                "audio_path": audio_path,
                "metadata": metadata,
                "validation": validation_results
            }
            
            logger.info(f"Video assembly completed successfully: {video_path}")
            return result
            
        except Exception as e:
            logger.error(f"Error assembling video: {e}")
            return {"success": False, "error": str(e)}
    
    def _generate_thumbnail(self, script: VideoScript, base_filename: str) -> Optional[str]:
        """Generate thumbnail for the video."""
        try:
            # Determine thumbnail style based on content
            style = self._determine_thumbnail_style(script)
            
            # Generate thumbnail
            thumbnail_filename = f"{base_filename}_thumbnail.jpg"
            thumbnail_path = self.video_api.generate_thumbnail(
                title=script.title,
                description=script.description,
                output_filename=thumbnail_filename,
                style=style
            )
            
            if thumbnail_path:
                logger.info(f"Thumbnail generated: {thumbnail_path}")
                return thumbnail_path
            else:
                logger.error("Failed to generate thumbnail")
                return None
                
        except Exception as e:
            logger.error(f"Error generating thumbnail: {e}")
            return None
    
    def _generate_video(self, 
                       script: VideoScript, 
                       audio_path: str, 
                       thumbnail_path: str, 
                       base_filename: str) -> Optional[str]:
        """Generate the main video."""
        try:
            # Combine script content for video generation
            script_content = self._combine_script_for_video(script)
            
            # Generate video
            video_filename = f"{base_filename}.mp4"
            video_path = self.video_api.generate_video(
                script_content=script_content,
                audio_path=audio_path,
                thumbnail_path=thumbnail_path,
                output_filename=video_filename
            )
            
            if video_path:
                logger.info(f"Video generated: {video_path}")
                return video_path
            else:
                logger.error("Failed to generate video")
                return None
                
        except Exception as e:
            logger.error(f"Error generating video: {e}")
            return None
    
    def _determine_thumbnail_style(self, script: VideoScript) -> str:
        """Determine the best thumbnail style based on script content."""
        try:
            # Analyze script content to determine style
            content_text = script.hook.content + " " + script.introduction.content
            
            # Check for keywords that suggest different styles
            if any(word in content_text.lower() for word in ['urgent', 'breaking', 'news', 'alert']):
                return "bold"
            elif any(word in content_text.lower() for word in ['tutorial', 'guide', 'how to', 'learn']):
                return "professional"
            elif any(word in content_text.lower() for word in ['motivation', 'inspiration', 'success', 'achieve']):
                return "energetic"
            elif any(word in content_text.lower() for word in ['review', 'comparison', 'analysis']):
                return "modern"
            else:
                return "modern"  # Default style
                
        except Exception as e:
            logger.error(f"Error determining thumbnail style: {e}")
            return "modern"
    
    def _combine_script_for_video(self, script: VideoScript) -> str:
        """Combine script sections for video generation."""
        try:
            sections = []
            
            # Add hook
            if script.hook.content:
                sections.append(f"HOOK: {script.hook.content}")
            
            # Add introduction
            if script.introduction.content:
                sections.append(f"INTRODUCTION: {script.introduction.content}")
            
            # Add main content
            for i, section in enumerate(script.main_content, 1):
                if section.content:
                    sections.append(f"POINT {i}: {section.content}")
            
            # Add conclusion
            if script.conclusion.content:
                sections.append(f"CONCLUSION: {script.conclusion.content}")
            
            # Add outro
            if script.outro.content:
                sections.append(f"OUTRO: {script.outro.content}")
            
            return "\n\n".join(sections)
            
        except Exception as e:
            logger.error(f"Error combining script for video: {e}")
            return script.title
    
    def _validate_outputs(self, video_path: str, thumbnail_path: str, audio_path: str) -> Dict[str, Any]:
        """Validate the generated outputs."""
        validation_results = {
            "video_valid": False,
            "thumbnail_valid": False,
            "audio_valid": False,
            "issues": [],
            "warnings": []
        }
        
        try:
            # Validate video file
            if os.path.exists(video_path):
                video_size = os.path.getsize(video_path)
                validation_results["video_valid"] = True
                validation_results["video_size_mb"] = video_size / (1024 * 1024)
                
                if video_size < 1024 * 1024:  # Less than 1MB
                    validation_results["warnings"].append("Video file is very small")
                elif video_size > 500 * 1024 * 1024:  # More than 500MB
                    validation_results["warnings"].append("Video file is very large")
            else:
                validation_results["issues"].append("Video file does not exist")
            
            # Validate thumbnail file
            if os.path.exists(thumbnail_path):
                thumbnail_size = os.path.getsize(thumbnail_path)
                validation_results["thumbnail_valid"] = True
                validation_results["thumbnail_size_kb"] = thumbnail_size / 1024
                
                if thumbnail_size < 10 * 1024:  # Less than 10KB
                    validation_results["warnings"].append("Thumbnail file is very small")
                elif thumbnail_size > 2 * 1024 * 1024:  # More than 2MB
                    validation_results["warnings"].append("Thumbnail file is too large")
            else:
                validation_results["issues"].append("Thumbnail file does not exist")
            
            # Validate audio file
            if os.path.exists(audio_path):
                audio_size = os.path.getsize(audio_path)
                validation_results["audio_valid"] = True
                validation_results["audio_size_mb"] = audio_size / (1024 * 1024)
                
                # Get audio duration
                duration = self.voice_synthesizer.elevenlabs_api.get_audio_duration(audio_path)
                if duration:
                    validation_results["audio_duration_seconds"] = duration
                    
                    if duration < 30:  # Less than 30 seconds
                        validation_results["warnings"].append("Audio is very short")
                    elif duration > 3600:  # More than 1 hour
                        validation_results["warnings"].append("Audio is very long")
            else:
                validation_results["issues"].append("Audio file does not exist")
            
            # Overall validation
            validation_results["overall_valid"] = (
                validation_results["video_valid"] and 
                validation_results["thumbnail_valid"] and 
                validation_results["audio_valid"]
            )
            
            logger.info(f"Validation completed: {validation_results['overall_valid']}")
            return validation_results
            
        except Exception as e:
            logger.error(f"Error validating outputs: {e}")
            validation_results["issues"].append(f"Validation error: {str(e)}")
            return validation_results
    
    def _create_video_metadata(self, 
                              script: VideoScript, 
                              video_path: str, 
                              thumbnail_path: str, 
                              audio_path: str) -> Dict[str, Any]:
        """Create metadata for the assembled video."""
        try:
            # Get file information
            video_size = os.path.getsize(video_path) if os.path.exists(video_path) else 0
            thumbnail_size = os.path.getsize(thumbnail_path) if os.path.exists(thumbnail_path) else 0
            audio_size = os.path.getsize(audio_path) if os.path.exists(audio_path) else 0
            
            # Get audio duration
            audio_duration = self.voice_synthesizer.elevenlabs_api.get_audio_duration(audio_path)
            
            metadata = {
                "title": script.title,
                "description": script.description,
                "keywords": script.keywords,
                "seo_score": script.seo_score,
                "engagement_score": script.engagement_score,
                "total_duration": script.total_duration,
                "word_count": script.word_count,
                "files": {
                    "video": {
                        "path": video_path,
                        "size_mb": video_size / (1024 * 1024),
                        "format": "mp4"
                    },
                    "thumbnail": {
                        "path": thumbnail_path,
                        "size_kb": thumbnail_size / 1024,
                        "format": "jpg"
                    },
                    "audio": {
                        "path": audio_path,
                        "size_mb": audio_size / (1024 * 1024),
                        "duration_seconds": audio_duration,
                        "format": "mp3"
                    }
                },
                "generation_info": {
                    "created_at": datetime.now().isoformat(),
                    "script_sections": len(script.main_content) + 4,  # hook, intro, conclusion, outro
                    "voice_synthesis": "elevenlabs",
                    "video_generation": "template" if not self.video_api.is_available() else "ai"
                },
                "branding": {
                    "channel_name": self.branding_config.get("channel_name", ""),
                    "niche": self.content_config.get("niche", ""),
                    "target_audience": self.content_config.get("target_audience", "")
                }
            }
            
            # Add script metadata if available
            if hasattr(script, 'metadata') and script.metadata:
                metadata["script_metadata"] = script.metadata
            
            logger.info("Video metadata created")
            return metadata
            
        except Exception as e:
            logger.error(f"Error creating video metadata: {e}")
            return {}
    
    def batch_assemble_videos(self, scripts_and_audio: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Assemble multiple videos in batch.
        
        Args:
            scripts_and_audio: List of dictionaries containing script and audio_path
            
        Returns:
            List of assembly results
        """
        results = []
        
        for i, item in enumerate(scripts_and_audio, 1):
            script = item.get("script")
            audio_path = item.get("audio_path")
            
            if not script or not audio_path:
                logger.error(f"Invalid item {i}: missing script or audio_path")
                results.append({"success": False, "error": "Missing script or audio_path"})
                continue
            
            logger.info(f"Assembling video {i}/{len(scripts_and_audio)}: {script.title}")
            
            result = self.assemble_video(script, audio_path)
            results.append(result)
            
            # Add delay between videos to avoid overwhelming the system
            if i < len(scripts_and_audio):
                time.sleep(5)
        
        successful = sum(1 for result in results if result.get("success", False))
        logger.info(f"Batch assembly completed: {successful}/{len(scripts_and_audio)} successful")
        
        return results
    
    def get_assembly_statistics(self) -> Dict[str, Any]:
        """Get statistics about video assembly."""
        try:
            # Count files in directories
            video_files = list(self.videos_dir.glob("*.mp4"))
            thumbnail_files = list(self.thumbnails_dir.glob("*.jpg"))
            
            # Calculate total sizes
            total_video_size = sum(f.stat().st_size for f in video_files)
            total_thumbnail_size = sum(f.stat().st_size for f in thumbnail_files)
            
            stats = {
                "total_videos": len(video_files),
                "total_thumbnails": len(thumbnail_files),
                "total_video_size_mb": total_video_size / (1024 * 1024),
                "total_thumbnail_size_mb": total_thumbnail_size / (1024 * 1024),
                "average_video_size_mb": (total_video_size / len(video_files)) / (1024 * 1024) if video_files else 0,
                "directories": {
                    "videos": str(self.videos_dir),
                    "thumbnails": str(self.thumbnails_dir)
                }
            }
            
            logger.info("Retrieved assembly statistics")
            return stats
            
        except Exception as e:
            logger.error(f"Error getting assembly statistics: {e}")
            return {}
    
    def cleanup_old_files(self, days: int = 30) -> Dict[str, int]:
        """Clean up old video and thumbnail files.
        
        Args:
            days: Number of days to keep files
            
        Returns:
            Dictionary with cleanup results
        """
        try:
            import time
            
            cutoff_time = time.time() - (days * 24 * 60 * 60)
            deleted_videos = 0
            deleted_thumbnails = 0
            
            # Clean up old video files
            for video_file in self.videos_dir.glob("*.mp4"):
                if video_file.stat().st_mtime < cutoff_time:
                    try:
                        video_file.unlink()
                        deleted_videos += 1
                        logger.info(f"Deleted old video file: {video_file}")
                    except Exception as e:
                        logger.error(f"Error deleting video file {video_file}: {e}")
            
            # Clean up old thumbnail files
            for thumbnail_file in self.thumbnails_dir.glob("*.jpg"):
                if thumbnail_file.stat().st_mtime < cutoff_time:
                    try:
                        thumbnail_file.unlink()
                        deleted_thumbnails += 1
                        logger.info(f"Deleted old thumbnail file: {thumbnail_file}")
                    except Exception as e:
                        logger.error(f"Error deleting thumbnail file {thumbnail_file}: {e}")
            
            result = {
                "deleted_videos": deleted_videos,
                "deleted_thumbnails": deleted_thumbnails,
                "total_deleted": deleted_videos + deleted_thumbnails
            }
            
            logger.info(f"Cleanup completed: {result['total_deleted']} files deleted")
            return result
            
        except Exception as e:
            logger.error(f"Error cleaning up old files: {e}")
            return {"deleted_videos": 0, "deleted_thumbnails": 0, "total_deleted": 0}
    
    def is_available(self) -> bool:
        """Check if video assembly is available.
        
        Returns:
            True if available, False otherwise
        """
        return self.video_api.is_available()
