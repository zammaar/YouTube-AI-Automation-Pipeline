"""
Pipeline Orchestrator
Main coordinator for the YouTube automation pipeline.
"""

import os
import json
import time
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List
from pathlib import Path
from loguru import logger

from .config_manager import config
from .topic_research import TopicResearch, Topic
from .script_generator import ScriptGenerator
from .voice_synthesizer import VoiceSynthesizer
from .video_assembler import VideoAssembler
from .upload_scheduler import UploadScheduler
from .analytics_tracker import AnalyticsTracker


class PipelineOrchestrator:
    """Main orchestrator for the YouTube automation pipeline."""
    
    def __init__(self):
        """Initialize the pipeline orchestrator."""
        self.config = config
        self.automation_config = config.get_automation_config()
        self.content_config = config.get_content_config()
        
        # Initialize all pipeline components
        self.topic_research = TopicResearch()
        self.script_generator = ScriptGenerator()
        self.voice_synthesizer = VoiceSynthesizer()
        self.video_assembler = VideoAssembler()
        self.upload_scheduler = UploadScheduler()
        self.analytics_tracker = AnalyticsTracker()
        
        # Create pipeline logs directory
        self.logs_dir = Path("logs")
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info("Pipeline orchestrator initialized")
    
    def run_full_pipeline(self, 
                         num_videos: int = 1,
                         auto_upload: bool = False,
                         quality_check: bool = True) -> Dict[str, Any]:
        """Run the complete automation pipeline.
        
        Args:
            num_videos: Number of videos to produce
            auto_upload: Whether to automatically upload videos
            quality_check: Whether to perform quality checks
            
        Returns:
            Pipeline execution results
        """
        try:
            logger.info(f"Starting full pipeline execution for {num_videos} videos")
            
            pipeline_start_time = datetime.now()
            results = {
                "pipeline_start_time": pipeline_start_time.isoformat(),
                "num_videos_requested": num_videos,
                "auto_upload": auto_upload,
                "quality_check": quality_check,
                "stages": {},
                "videos_created": [],
                "errors": [],
                "warnings": []
            }
            
            # Stage 1: Topic Research
            logger.info("Stage 1: Topic Research")
            topics = self._run_topic_research(num_videos * 2)  # Get extra topics for backup
            results["stages"]["topic_research"] = {
                "status": "completed" if topics else "failed",
                "topics_found": len(topics) if topics else 0
            }
            
            if not topics:
                results["errors"].append("No topics found")
                return results
            
            # Stage 2: Script Generation
            logger.info("Stage 2: Script Generation")
            scripts = self._run_script_generation(topics[:num_videos])
            results["stages"]["script_generation"] = {
                "status": "completed" if scripts else "failed",
                "scripts_generated": len(scripts) if scripts else 0
            }
            
            if not scripts:
                results["errors"].append("No scripts generated")
                return results
            
            # Stage 3: Voice Synthesis
            logger.info("Stage 3: Voice Synthesis")
            audio_files = self._run_voice_synthesis(scripts)
            results["stages"]["voice_synthesis"] = {
                "status": "completed" if audio_files else "failed",
                "audio_files_generated": len(audio_files) if audio_files else 0
            }
            
            if not audio_files:
                results["errors"].append("No audio files generated")
                return results
            
            # Stage 4: Video Assembly
            logger.info("Stage 4: Video Assembly")
            videos = self._run_video_assembly(scripts, audio_files)
            results["stages"]["video_assembly"] = {
                "status": "completed" if videos else "failed",
                "videos_assembled": len(videos) if videos else 0
            }
            
            if not videos:
                results["errors"].append("No videos assembled")
                return results
            
            # Stage 5: Quality Check (if enabled)
            if quality_check:
                logger.info("Stage 5: Quality Check")
                quality_results = self._run_quality_checks(videos)
                results["stages"]["quality_check"] = quality_results
                
                # Filter out videos that failed quality checks
                videos = [video for video in videos if video.get("quality_passed", False)]
                results["warnings"].append(f"{len(videos)} videos passed quality checks")
            
            # Stage 6: Upload (if enabled)
            if auto_upload and videos:
                logger.info("Stage 6: Upload and Scheduling")
                upload_results = self._run_upload_process(videos)
                results["stages"]["upload"] = upload_results
            else:
                results["stages"]["upload"] = {"status": "skipped", "reason": "auto_upload disabled or no videos"}
            
            # Store video information
            results["videos_created"] = videos
            
            # Calculate execution time
            pipeline_end_time = datetime.now()
            execution_time = (pipeline_end_time - pipeline_start_time).total_seconds()
            results["pipeline_end_time"] = pipeline_end_time.isoformat()
            results["execution_time_seconds"] = execution_time
            
            # Save pipeline results
            self._save_pipeline_results(results)
            
            logger.info(f"Pipeline execution completed in {execution_time:.2f} seconds")
            return results
            
        except Exception as e:
            logger.error(f"Pipeline execution failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "pipeline_start_time": datetime.now().isoformat(),
                "stages": {}
            }
    
    def _run_topic_research(self, num_topics: int) -> List[Topic]:
        """Run topic research stage."""
        try:
            if not self.topic_research:
                logger.error("Topic research module not available")
                return []
            
            topics = self.topic_research.get_top_topics(num_topics)
            
            if topics:
                # Save topics for reference
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                topics_file = f"data/topics/pipeline_topics_{timestamp}.json"
                self.topic_research.save_topics(topics, topics_file)
                
                logger.info(f"Topic research completed: {len(topics)} topics found")
                return topics
            else:
                logger.error("No topics found")
                return []
                
        except Exception as e:
            logger.error(f"Topic research failed: {e}")
            return []
    
    def _run_script_generation(self, topics: List[Topic]) -> List:
        """Run script generation stage."""
        try:
            if not self.script_generator:
                logger.error("Script generator not available")
                return []
            
            scripts = self.script_generator.generate_scripts_for_topics(topics)
            
            if scripts:
                logger.info(f"Script generation completed: {len(scripts)} scripts generated")
                return scripts
            else:
                logger.error("No scripts generated")
                return []
                
        except Exception as e:
            logger.error(f"Script generation failed: {e}")
            return []
    
    def _run_voice_synthesis(self, scripts: List) -> List[str]:
        """Run voice synthesis stage."""
        try:
            if not self.voice_synthesizer.is_available():
                logger.error("Voice synthesizer not available")
                return []
            
            audio_files = []
            
            for i, script in enumerate(scripts, 1):
                logger.info(f"Synthesizing voice for script {i}/{len(scripts)}: {script.title}")
                
                audio_path = self.voice_synthesizer.synthesize_script(script)
                
                if audio_path:
                    audio_files.append(audio_path)
                    logger.info(f"Voice synthesis completed: {audio_path}")
                else:
                    logger.error(f"Voice synthesis failed for script: {script.title}")
            
            if audio_files:
                logger.info(f"Voice synthesis stage completed: {len(audio_files)} audio files generated")
                return audio_files
            else:
                logger.error("No audio files generated")
                return []
                
        except Exception as e:
            logger.error(f"Voice synthesis failed: {e}")
            return []
    
    def _run_video_assembly(self, scripts: List, audio_files: List[str]) -> List[Dict[str, Any]]:
        """Run video assembly stage."""
        try:
            if not self.video_assembler.is_available():
                logger.error("Video assembler not available")
                return []
            
            videos = []
            
            for i, (script, audio_path) in enumerate(zip(scripts, audio_files), 1):
                logger.info(f"Assembling video {i}/{len(scripts)}: {script.title}")
                
                assembly_result = self.video_assembler.assemble_video(script, audio_path)
                
                if assembly_result.get("success", False):
                    videos.append(assembly_result)
                    logger.info(f"Video assembly completed: {assembly_result['video_path']}")
                else:
                    logger.error(f"Video assembly failed for script: {script.title}")
            
            if videos:
                logger.info(f"Video assembly stage completed: {len(videos)} videos assembled")
                return videos
            else:
                logger.error("No videos assembled")
                return []
                
        except Exception as e:
            logger.error(f"Video assembly failed: {e}")
            return []
    
    def _run_quality_checks(self, videos: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Run quality checks on generated videos."""
        try:
            quality_results = {
                "status": "completed",
                "videos_checked": len(videos),
                "passed": 0,
                "failed": 0,
                "issues": []
            }
            
            for video in videos:
                video_path = video.get("video_path")
                thumbnail_path = video.get("thumbnail_path")
                audio_path = video.get("audio_path")
                
                if not all([video_path, thumbnail_path, audio_path]):
                    quality_results["failed"] += 1
                    quality_results["issues"].append(f"Missing files for video: {video.get('metadata', {}).get('title', 'Unknown')}")
                    video["quality_passed"] = False
                    continue
                
                # Check file existence and sizes
                all_files_exist = all(os.path.exists(path) for path in [video_path, thumbnail_path, audio_path])
                
                if not all_files_exist:
                    quality_results["failed"] += 1
                    quality_results["issues"].append(f"Missing files for video: {video.get('metadata', {}).get('title', 'Unknown')}")
                    video["quality_passed"] = False
                    continue
                
                # Check file sizes
                video_size = os.path.getsize(video_path)
                thumbnail_size = os.path.getsize(thumbnail_path)
                audio_size = os.path.getsize(audio_path)
                
                # Basic quality checks
                if video_size < 1024 * 1024:  # Less than 1MB
                    quality_results["failed"] += 1
                    quality_results["issues"].append(f"Video file too small: {video.get('metadata', {}).get('title', 'Unknown')}")
                    video["quality_passed"] = False
                    continue
                
                if thumbnail_size < 10 * 1024:  # Less than 10KB
                    quality_results["failed"] += 1
                    quality_results["issues"].append(f"Thumbnail file too small: {video.get('metadata', {}).get('title', 'Unknown')}")
                    video["quality_passed"] = False
                    continue
                
                if audio_size < 100 * 1024:  # Less than 100KB
                    quality_results["failed"] += 1
                    quality_results["issues"].append(f"Audio file too small: {video.get('metadata', {}).get('title', 'Unknown')}")
                    video["quality_passed"] = False
                    continue
                
                # All checks passed
                quality_results["passed"] += 1
                video["quality_passed"] = True
            
            logger.info(f"Quality checks completed: {quality_results['passed']}/{quality_results['videos_checked']} passed")
            return quality_results
            
        except Exception as e:
            logger.error(f"Quality checks failed: {e}")
            return {"status": "failed", "error": str(e)}
    
    def _run_upload_process(self, videos: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Run upload and scheduling process."""
        try:
            if not self.upload_scheduler.is_available():
                logger.error("Upload scheduler not available")
                return {"status": "failed", "error": "Upload scheduler not available"}
            
            # Prepare videos for upload
            upload_data = []
            for video in videos:
                upload_data.append({
                    "video_path": video["video_path"],
                    "thumbnail_path": video["thumbnail_path"],
                    "metadata": video["metadata"]
                })
            
            # Upload videos
            upload_results = self.upload_scheduler.batch_upload_videos(upload_data)
            
            # Process results
            successful_uploads = [result for result in upload_results if result.get("success", False)]
            failed_uploads = [result for result in upload_results if not result.get("success", False)]
            
            upload_summary = {
                "status": "completed",
                "total_videos": len(videos),
                "successful_uploads": len(successful_uploads),
                "failed_uploads": len(failed_uploads),
                "upload_results": upload_results
            }
            
            logger.info(f"Upload process completed: {len(successful_uploads)}/{len(videos)} successful")
            return upload_summary
            
        except Exception as e:
            logger.error(f"Upload process failed: {e}")
            return {"status": "failed", "error": str(e)}
    
    def _save_pipeline_results(self, results: Dict[str, Any]) -> None:
        """Save pipeline execution results."""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            results_file = self.logs_dir / f"pipeline_results_{timestamp}.json"
            
            with open(results_file, 'w') as f:
                json.dump(results, f, indent=2)
            
            logger.info(f"Pipeline results saved: {results_file}")
            
        except Exception as e:
            logger.error(f"Error saving pipeline results: {e}")
    
    def run_daily_automation(self) -> Dict[str, Any]:
        """Run daily automation workflow."""
        try:
            logger.info("Starting daily automation workflow")
            
            # Get daily video count from configuration
            daily_videos = self.automation_config.get("daily_videos", 1)
            auto_upload = self.automation_config.get("auto_upload", False)
            quality_check = self.automation_config.get("quality_check", True)
            
            # Run the full pipeline
            results = self.run_full_pipeline(
                num_videos=daily_videos,
                auto_upload=auto_upload,
                quality_check=quality_check
            )
            
            # Send notification if configured
            self._send_notification(results)
            
            logger.info("Daily automation workflow completed")
            return results
            
        except Exception as e:
            logger.error(f"Daily automation failed: {e}")
            return {"success": False, "error": str(e)}
    
    def _send_notification(self, results: Dict[str, Any]) -> None:
        """Send notification about pipeline results."""
        try:
            # This would integrate with email, Slack, or other notification services
            # For now, just log the results
            
            if results.get("videos_created"):
                num_videos = len(results["videos_created"])
                logger.info(f"Daily automation completed: {num_videos} videos created")
            else:
                logger.warning("Daily automation completed with no videos created")
                
        except Exception as e:
            logger.error(f"Error sending notification: {e}")
    
    def get_pipeline_status(self) -> Dict[str, Any]:
        """Get current status of all pipeline components."""
        try:
            status = {
                "timestamp": datetime.now().isoformat(),
                "components": {
                    "topic_research": {
                        "available": self.topic_research is not None,
                        "status": "ready"
                    },
                    "script_generator": {
                        "available": self.script_generator is not None,
                        "openai_available": self.script_generator.openai_service.is_available() if self.script_generator else False,
                        "status": "ready" if self.script_generator and self.script_generator.openai_service.is_available() else "not_ready"
                    },
                    "voice_synthesizer": {
                        "available": self.voice_synthesizer.is_available(),
                        "status": "ready" if self.voice_synthesizer.is_available() else "not_ready"
                    },
                    "video_assembler": {
                        "available": self.video_assembler.is_available(),
                        "status": "ready" if self.video_assembler.is_available() else "not_ready"
                    },
                    "upload_scheduler": {
                        "available": self.upload_scheduler.is_available(),
                        "status": "ready" if self.upload_scheduler.is_available() else "not_ready"
                    },
                    "analytics_tracker": {
                        "available": self.analytics_tracker.is_available(),
                        "status": "ready" if self.analytics_tracker.is_available() else "not_ready"
                    }
                },
                "configuration": {
                    "automation_enabled": self.automation_config.get("enabled", False),
                    "daily_videos": self.automation_config.get("daily_videos", 1),
                    "auto_upload": self.automation_config.get("auto_upload", False),
                    "quality_check": self.automation_config.get("quality_check", True)
                }
            }
            
            # Determine overall pipeline status
            all_ready = all(
                component["status"] == "ready" 
                for component in status["components"].values()
            )
            
            status["overall_status"] = "ready" if all_ready else "not_ready"
            
            return status
            
        except Exception as e:
            logger.error(f"Error getting pipeline status: {e}")
            return {"error": str(e)}
    
    def validate_configuration(self) -> Dict[str, Any]:
        """Validate the pipeline configuration."""
        try:
            validation_results = {
                "is_valid": True,
                "issues": [],
                "warnings": [],
                "components": {}
            }
            
            # Validate configuration file
            if not self.config.validate_config():
                validation_results["is_valid"] = False
                validation_results["issues"].append("Configuration validation failed")
            
            # Check each component
            components = [
                ("topic_research", self.topic_research),
                ("script_generator", self.script_generator),
                ("voice_synthesizer", self.voice_synthesizer),
                ("video_assembler", self.video_assembler),
                ("upload_scheduler", self.upload_scheduler),
                ("analytics_tracker", self.analytics_tracker)
            ]
            
            for name, component in components:
                if component is None:
                    validation_results["components"][name] = {"status": "missing", "error": "Component not initialized"}
                    validation_results["warnings"].append(f"{name} component not available")
                else:
                    validation_results["components"][name] = {"status": "available"}
            
            logger.info(f"Configuration validation completed: {validation_results['is_valid']}")
            return validation_results
            
        except Exception as e:
            logger.error(f"Error validating configuration: {e}")
            return {"is_valid": False, "error": str(e)}
    
    def cleanup_old_files(self, days: int = 30) -> Dict[str, int]:
        """Clean up old files from all pipeline components."""
        try:
            cleanup_results = {
                "topics_cleaned": 0,
                "scripts_cleaned": 0,
                "audio_cleaned": 0,
                "videos_cleaned": 0,
                "thumbnails_cleaned": 0,
                "analytics_cleaned": 0,
                "logs_cleaned": 0
            }
            
            # Clean up from each component
            if self.voice_synthesizer:
                audio_cleaned = self.voice_synthesizer.cleanup_old_audio_files(days)
                cleanup_results["audio_cleaned"] = audio_cleaned
            
            if self.video_assembler:
                video_cleanup = self.video_assembler.cleanup_old_files(days)
                cleanup_results["videos_cleaned"] = video_cleanup.get("deleted_videos", 0)
                cleanup_results["thumbnails_cleaned"] = video_cleanup.get("deleted_thumbnails", 0)
            
            # Clean up logs
            import time
            cutoff_time = time.time() - (days * 24 * 60 * 60)
            for log_file in self.logs_dir.glob("*.json"):
                if log_file.stat().st_mtime < cutoff_time:
                    try:
                        log_file.unlink()
                        cleanup_results["logs_cleaned"] += 1
                    except Exception as e:
                        logger.error(f"Error deleting log file {log_file}: {e}")
            
            total_cleaned = sum(cleanup_results.values())
            logger.info(f"Cleanup completed: {total_cleaned} files removed")
            
            return cleanup_results
            
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")
            return {}
    
    def is_ready(self) -> bool:
        """Check if the pipeline is ready to run.
        
        Returns:
            True if ready, False otherwise
        """
        try:
            status = self.get_pipeline_status()
            return status.get("overall_status") == "ready"
        except Exception as e:
            logger.error(f"Error checking pipeline readiness: {e}")
            return False
