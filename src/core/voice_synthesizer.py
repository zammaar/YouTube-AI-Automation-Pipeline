"""
Voice Synthesizer Module
Orchestrates voice synthesis for video scripts using ElevenLabs API.
"""

import os
import time
from datetime import datetime
from typing import List, Dict, Any, Optional
from pathlib import Path
from loguru import logger

from .config_manager import config
from ..apis.elevenlabs_api import ElevenLabsAPI
from ..apis.openai_api import VideoScript, ScriptSection


class VoiceSynthesizer:
    """Handles voice synthesis for video scripts."""
    
    def __init__(self):
        """Initialize voice synthesizer."""
        self.elevenlabs_api = ElevenLabsAPI()
        self.content_config = config.get_content_config()
        self.branding_config = config.get_branding_config()
        
        # Create voiceovers directory if it doesn't exist
        self.voiceovers_dir = Path("data/voiceovers")
        self.voiceovers_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info("Voice synthesizer initialized")
    
    def synthesize_script(self, script: VideoScript, output_filename: Optional[str] = None) -> Optional[str]:
        """Synthesize voice for a complete video script.
        
        Args:
            script: Video script to synthesize
            output_filename: Optional output filename
            
        Returns:
            Path to generated audio file or None if failed
        """
        if not self.elevenlabs_api.is_available():
            logger.error("ElevenLabs API not available")
            return None
        
        try:
            logger.info(f"Synthesizing voice for script: {script.title}")
            
            # Combine all script sections into one text
            full_text = self._combine_script_sections(script)
            
            # Optimize audio settings based on content
            optimized_settings = self.elevenlabs_api.optimize_audio_settings(full_text)
            
            # Generate filename if not provided
            if not output_filename:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                safe_title = "".join(c for c in script.title if c.isalnum() or c in (' ', '-', '_')).rstrip()
                safe_title = safe_title.replace(' ', '_')[:30]
                output_filename = f"voiceover_{safe_title}_{timestamp}.mp3"
            
            # Synthesize the complete script
            audio_path = self.elevenlabs_api.synthesize_script(
                full_text,
                output_filename,
                chunk_size=1000
            )
            
            if audio_path:
                # Get audio duration and validate
                duration = self.elevenlabs_api.get_audio_duration(audio_path)
                if duration:
                    logger.info(f"Voice synthesis completed: {audio_path} (Duration: {duration:.2f}s)")
                    
                    # Validate duration matches expected script duration
                    expected_duration = script.total_duration
                    duration_diff = abs(duration - expected_duration)
                    
                    if duration_diff > 30:  # More than 30 seconds difference
                        logger.warning(f"Audio duration ({duration:.2f}s) differs significantly from expected ({expected_duration}s)")
                    
                    return audio_path
                else:
                    logger.error("Failed to get audio duration")
                    return None
            else:
                logger.error("Failed to synthesize voice")
                return None
                
        except Exception as e:
            logger.error(f"Error synthesizing script: {e}")
            return None
    
    def synthesize_script_sections(self, script: VideoScript, output_dir: Optional[str] = None) -> Dict[str, str]:
        """Synthesize voice for each script section separately.
        
        Args:
            script: Video script to synthesize
            output_dir: Optional output directory
            
        Returns:
            Dictionary mapping section names to audio file paths
        """
        if not self.elevenlabs_api.is_available():
            logger.error("ElevenLabs API not available")
            return {}
        
        try:
            logger.info(f"Synthesizing voice sections for script: {script.title}")
            
            if output_dir:
                output_path = Path(output_dir)
                output_path.mkdir(parents=True, exist_ok=True)
            else:
                output_path = self.voiceovers_dir
            
            # Generate base filename
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            safe_title = "".join(c for c in script.title if c.isalnum() or c in (' ', '-', '_')).rstrip()
            safe_title = safe_title.replace(' ', '_')[:20]
            
            audio_files = {}
            
            # Synthesize each section
            sections = [
                ("hook", script.hook),
                ("introduction", script.introduction),
                ("conclusion", script.conclusion),
                ("outro", script.outro)
            ]
            
            # Add main content sections
            for i, section in enumerate(script.main_content):
                sections.append((f"main_content_{i}", section))
            
            for section_name, section in sections:
                if not section.content.strip():
                    continue
                
                # Optimize settings for this section
                optimized_settings = self.elevenlabs_api.optimize_audio_settings(section.content)
                
                # Generate filename for this section
                section_filename = f"{safe_title}_{section_name}_{timestamp}.mp3"
                section_path = output_path / section_filename
                
                # Synthesize this section
                audio_path = self.elevenlabs_api.synthesize_speech(
                    section.content,
                    str(section_path),
                    stability=optimized_settings["stability"],
                    similarity_boost=optimized_settings["similarity_boost"]
                )
                
                if audio_path:
                    audio_files[section_name] = audio_path
                    logger.info(f"Synthesized section '{section_name}': {audio_path}")
                else:
                    logger.error(f"Failed to synthesize section: {section_name}")
                
                # Add delay between sections to avoid rate limiting
                time.sleep(1)
            
            logger.info(f"Synthesized {len(audio_files)} script sections")
            return audio_files
            
        except Exception as e:
            logger.error(f"Error synthesizing script sections: {e}")
            return {}
    
    def _combine_script_sections(self, script: VideoScript) -> str:
        """Combine all script sections into a single text.
        
        Args:
            script: Video script to combine
            
        Returns:
            Combined script text
        """
        sections = []
        
        # Add hook
        if script.hook.content:
            sections.append(script.hook.content)
        
        # Add introduction
        if script.introduction.content:
            sections.append(script.introduction.content)
        
        # Add main content sections
        for i, section in enumerate(script.main_content, 1):
            if section.content:
                sections.append(f"Point {i}: {section.content}")
        
        # Add conclusion
        if script.conclusion.content:
            sections.append(script.conclusion.content)
        
        # Add outro
        if script.outro.content:
            sections.append(script.outro.content)
        
        # Join sections with natural pauses
        combined_text = " ".join(sections)
        
        # Add natural pauses and breathing room
        combined_text = combined_text.replace(". ", ". ")
        combined_text = combined_text.replace("! ", "! ")
        combined_text = combined_text.replace("? ", "? ")
        
        return combined_text
    
    def create_script_with_timing(self, script: VideoScript, audio_path: str) -> Dict[str, Any]:
        """Create a script with timing information based on audio duration.
        
        Args:
            script: Original video script
            audio_path: Path to generated audio file
            
        Returns:
            Script with timing information
        """
        try:
            # Get total audio duration
            total_duration = self.elevenlabs_api.get_audio_duration(audio_path)
            if not total_duration:
                logger.error("Could not get audio duration")
                return {}
            
            # Calculate timing for each section
            script_with_timing = {
                "title": script.title,
                "description": script.description,
                "total_duration": total_duration,
                "sections": []
            }
            
            current_time = 0.0
            
            # Hook timing
            if script.hook.content:
                hook_duration = min(script.hook.duration_seconds, total_duration * 0.1)
                script_with_timing["sections"].append({
                    "name": "hook",
                    "title": script.hook.title,
                    "content": script.hook.content,
                    "start_time": current_time,
                    "end_time": current_time + hook_duration,
                    "duration": hook_duration
                })
                current_time += hook_duration
            
            # Introduction timing
            if script.introduction.content:
                intro_duration = min(script.introduction.duration_seconds, total_duration * 0.15)
                script_with_timing["sections"].append({
                    "name": "introduction",
                    "title": script.introduction.title,
                    "content": script.introduction.content,
                    "start_time": current_time,
                    "end_time": current_time + intro_duration,
                    "duration": intro_duration
                })
                current_time += intro_duration
            
            # Main content timing
            main_content_duration = total_duration * 0.6  # 60% of total time
            section_duration = main_content_duration / len(script.main_content) if script.main_content else 0
            
            for i, section in enumerate(script.main_content):
                if section.content:
                    script_with_timing["sections"].append({
                        "name": f"main_content_{i}",
                        "title": section.title,
                        "content": section.content,
                        "start_time": current_time,
                        "end_time": current_time + section_duration,
                        "duration": section_duration
                    })
                    current_time += section_duration
            
            # Conclusion timing
            if script.conclusion.content:
                conclusion_duration = min(script.conclusion.duration_seconds, total_duration * 0.1)
                script_with_timing["sections"].append({
                    "name": "conclusion",
                    "title": script.conclusion.title,
                    "content": script.conclusion.content,
                    "start_time": current_time,
                    "end_time": current_time + conclusion_duration,
                    "duration": conclusion_duration
                })
                current_time += conclusion_duration
            
            # Outro timing
            if script.outro.content:
                outro_duration = min(script.outro.duration_seconds, total_duration * 0.05)
                script_with_timing["sections"].append({
                    "name": "outro",
                    "title": script.outro.title,
                    "content": script.outro.content,
                    "start_time": current_time,
                    "end_time": current_time + outro_duration,
                    "duration": outro_duration
                })
            
            logger.info("Created script with timing information")
            return script_with_timing
            
        except Exception as e:
            logger.error(f"Error creating script with timing: {e}")
            return {}
    
    def validate_audio_quality(self, audio_path: str) -> Dict[str, Any]:
        """Validate the quality of generated audio.
        
        Args:
            audio_path: Path to audio file
            
        Returns:
            Validation results
        """
        validation_results = {
            "is_valid": True,
            "issues": [],
            "warnings": [],
            "audio_info": {}
        }
        
        try:
            # Check if file exists
            if not os.path.exists(audio_path):
                validation_results["is_valid"] = False
                validation_results["issues"].append("Audio file does not exist")
                return validation_results
            
            # Get file size
            file_size = os.path.getsize(audio_path)
            validation_results["audio_info"]["file_size_mb"] = file_size / (1024 * 1024)
            
            # Check file size (should be reasonable for audio)
            if file_size < 1024:  # Less than 1KB
                validation_results["is_valid"] = False
                validation_results["issues"].append("Audio file is too small")
            elif file_size > 100 * 1024 * 1024:  # More than 100MB
                validation_results["warnings"].append("Audio file is very large")
            
            # Get audio duration
            duration = self.elevenlabs_api.get_audio_duration(audio_path)
            if duration:
                validation_results["audio_info"]["duration_seconds"] = duration
                validation_results["audio_info"]["duration_minutes"] = duration / 60
                
                # Check duration
                if duration < 10:  # Less than 10 seconds
                    validation_results["warnings"].append("Audio is very short")
                elif duration > 3600:  # More than 1 hour
                    validation_results["warnings"].append("Audio is very long")
            else:
                validation_results["is_valid"] = False
                validation_results["issues"].append("Could not determine audio duration")
            
            # Check file extension
            if not audio_path.lower().endswith('.mp3'):
                validation_results["warnings"].append("Audio file is not in MP3 format")
            
            logger.info(f"Audio validation completed: {validation_results['is_valid']}")
            return validation_results
            
        except Exception as e:
            logger.error(f"Error validating audio quality: {e}")
            validation_results["is_valid"] = False
            validation_results["issues"].append(f"Validation error: {str(e)}")
            return validation_results
    
    def get_voice_synthesis_stats(self) -> Dict[str, Any]:
        """Get statistics about voice synthesis.
        
        Returns:
            Dictionary with synthesis statistics
        """
        try:
            # Get usage info from ElevenLabs
            usage_info = self.elevenlabs_api.get_usage_info()
            
            # Count local audio files
            audio_files = list(self.voiceovers_dir.glob("*.mp3"))
            
            stats = {
                "local_audio_files": len(audio_files),
                "elevenlabs_usage": usage_info or {},
                "voiceovers_directory": str(self.voiceovers_dir)
            }
            
            # Calculate total local audio duration
            total_duration = 0
            for audio_file in audio_files:
                duration = self.elevenlabs_api.get_audio_duration(str(audio_file))
                if duration:
                    total_duration += duration
            
            stats["total_local_duration_seconds"] = total_duration
            stats["total_local_duration_minutes"] = total_duration / 60
            
            logger.info("Retrieved voice synthesis statistics")
            return stats
            
        except Exception as e:
            logger.error(f"Error getting voice synthesis stats: {e}")
            return {}
    
    def cleanup_old_audio_files(self, days: int = 30) -> int:
        """Clean up old audio files.
        
        Args:
            days: Number of days to keep files
            
        Returns:
            Number of files deleted
        """
        try:
            import time
            
            cutoff_time = time.time() - (days * 24 * 60 * 60)
            deleted_count = 0
            
            for audio_file in self.voiceovers_dir.glob("*.mp3"):
                if audio_file.stat().st_mtime < cutoff_time:
                    try:
                        audio_file.unlink()
                        deleted_count += 1
                        logger.info(f"Deleted old audio file: {audio_file}")
                    except Exception as e:
                        logger.error(f"Error deleting file {audio_file}: {e}")
            
            logger.info(f"Cleaned up {deleted_count} old audio files")
            return deleted_count
            
        except Exception as e:
            logger.error(f"Error cleaning up old audio files: {e}")
            return 0
    
    def is_available(self) -> bool:
        """Check if voice synthesis is available.
        
        Returns:
            True if available, False otherwise
        """
        return self.elevenlabs_api.is_available()
