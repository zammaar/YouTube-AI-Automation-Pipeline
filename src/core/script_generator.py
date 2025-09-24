"""
Script Generator Module
Orchestrates the script generation process using OpenAI API.
"""

import json
import os
from datetime import datetime
from typing import List, Dict, Any, Optional
from pathlib import Path
from loguru import logger

from .config_manager import config
from .topic_research import Topic
from ..apis.openai_api import OpenAIService, VideoScript


class ScriptGenerator:
    """Handles automated script generation for video topics."""
    
    def __init__(self):
        """Initialize script generator."""
        self.openai_service = OpenAIService()
        self.content_config = config.get_content_config()
        self.branding_config = config.get_branding_config()
        
        # Create scripts directory if it doesn't exist
        self.scripts_dir = Path("data/scripts")
        self.scripts_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info("Script generator initialized")
    
    def generate_script_for_topic(self, topic: Topic) -> Optional[VideoScript]:
        """Generate a complete script for a given topic.
        
        Args:
            topic: Topic object with metadata
            
        Returns:
            Generated video script or None if failed
        """
        if not self.openai_service.is_available():
            logger.error("OpenAI service not available")
            return None
        
        try:
            logger.info(f"Generating script for topic: {topic.title}")
            
            # Generate the script using OpenAI
            script = self.openai_service.generate_script(
                topic=topic.title,
                target_audience=self.content_config.get("target_audience", "adults 25-45"),
                video_length=self.content_config.get("video_length", "8-12 minutes"),
                niche=self.content_config.get("niche", "self-improvement")
            )
            
            if not script:
                logger.error("Failed to generate script")
                return None
            
            # Enhance script with topic metadata
            script = self._enhance_script_with_topic_data(script, topic)
            
            # Apply branding and channel-specific customizations
            script = self._apply_branding(script)
            
            # Save the script
            filename = self._generate_filename(topic)
            if self.openai_service.save_script(script, filename):
                logger.info(f"Script saved successfully: {filename}")
                return script
            else:
                logger.error("Failed to save script")
                return None
                
        except Exception as e:
            logger.error(f"Error generating script for topic {topic.title}: {e}")
            return None
    
    def generate_scripts_for_topics(self, topics: List[Topic]) -> List[VideoScript]:
        """Generate scripts for multiple topics.
        
        Args:
            topics: List of topics to generate scripts for
            
        Returns:
            List of generated scripts
        """
        generated_scripts = []
        
        for i, topic in enumerate(topics, 1):
            logger.info(f"Generating script {i}/{len(topics)}: {topic.title}")
            
            script = self.generate_script_for_topic(topic)
            if script:
                generated_scripts.append(script)
            else:
                logger.warning(f"Failed to generate script for topic: {topic.title}")
            
            # Add delay to avoid rate limiting
            if i < len(topics):
                time.sleep(2)
        
        logger.info(f"Generated {len(generated_scripts)} scripts out of {len(topics)} topics")
        return generated_scripts
    
    def _enhance_script_with_topic_data(self, script: VideoScript, topic: Topic) -> VideoScript:
        """Enhance script with topic-specific metadata."""
        try:
            # Add topic keywords to script keywords
            script.keywords.extend(topic.keywords)
            script.keywords = list(set(script.keywords))  # Remove duplicates
            
            # Update description with topic information
            if topic.description:
                script.description = f"{script.description}\n\n{topic.description}"
            
            # Add topic metadata to script
            if not hasattr(script, 'metadata'):
                script.metadata = {}
            
            script.metadata.update({
                'topic_source': topic.source,
                'topic_trending_score': topic.trending_score,
                'topic_competition_level': topic.competition_level,
                'topic_difficulty': topic.difficulty,
                'topic_potential_views': topic.potential_views,
                'topic_category': topic.category,
                'topic_created_at': topic.created_at.isoformat()
            })
            
            return script
            
        except Exception as e:
            logger.error(f"Error enhancing script with topic data: {e}")
            return script
    
    def _apply_branding(self, script: VideoScript) -> VideoScript:
        """Apply channel branding and customizations to the script."""
        try:
            channel_name = self.branding_config.get("channel_name", "Your Channel Name")
            
            # Customize outro with channel branding
            branded_outro = f"""
{script.outro.content}

Thanks for watching! If you found this helpful, make sure to:
- Hit the like button
- Subscribe to {channel_name} for more content like this
- Turn on notifications so you don't miss new videos
- Leave a comment below with your thoughts

See you in the next video!
"""
            
            script.outro.content = branded_outro.strip()
            
            # Add channel name to description
            script.description = f"{script.description}\n\n---\n{channel_name} - {self.content_config.get('niche', 'self-improvement').title()} Content"
            
            return script
            
        except Exception as e:
            logger.error(f"Error applying branding: {e}")
            return script
    
    def _generate_filename(self, topic: Topic) -> str:
        """Generate filename for the script."""
        timestamp = datetime.now().strftime("%Y-%m-%d")
        safe_title = "".join(c for c in topic.title if c.isalnum() or c in (' ', '-', '_')).rstrip()
        safe_title = safe_title.replace(' ', '_')[:50]  # Limit length
        
        filename = f"{timestamp}_script_{safe_title}.json"
        return str(self.scripts_dir / filename)
    
    def load_script(self, filename: str) -> Optional[VideoScript]:
        """Load a script from file.
        
        Args:
            filename: Path to script file
            
        Returns:
            Loaded script or None if failed
        """
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                script_data = json.load(f)
            
            # Reconstruct VideoScript object
            from ..apis.openai_api import ScriptSection
            
            hook = ScriptSection(
                title=script_data['hook']['title'],
                content=script_data['hook']['content'],
                duration_seconds=script_data['hook']['duration_seconds'],
                keywords=script_data['hook']['keywords']
            )
            
            introduction = ScriptSection(
                title=script_data['introduction']['title'],
                content=script_data['introduction']['content'],
                duration_seconds=script_data['introduction']['duration_seconds'],
                keywords=script_data['introduction']['keywords']
            )
            
            main_content = [
                ScriptSection(
                    title=section['title'],
                    content=section['content'],
                    duration_seconds=section['duration_seconds'],
                    keywords=section['keywords']
                )
                for section in script_data['main_content']
            ]
            
            conclusion = ScriptSection(
                title=script_data['conclusion']['title'],
                content=script_data['conclusion']['content'],
                duration_seconds=script_data['conclusion']['duration_seconds'],
                keywords=script_data['conclusion']['keywords']
            )
            
            outro = ScriptSection(
                title=script_data['outro']['title'],
                content=script_data['outro']['content'],
                duration_seconds=script_data['outro']['duration_seconds'],
                keywords=script_data['outro']['keywords']
            )
            
            script = VideoScript(
                title=script_data['title'],
                description=script_data['description'],
                hook=hook,
                introduction=introduction,
                main_content=main_content,
                conclusion=conclusion,
                outro=outro,
                total_duration=script_data['total_duration'],
                word_count=script_data['word_count'],
                keywords=script_data['keywords'],
                seo_score=script_data['seo_score'],
                engagement_score=script_data['engagement_score']
            )
            
            # Add metadata if present
            if 'metadata' in script_data:
                script.metadata = script_data['metadata']
            
            logger.info(f"Script loaded from {filename}")
            return script
            
        except Exception as e:
            logger.error(f"Error loading script from {filename}: {e}")
            return None
    
    def get_recent_scripts(self, days: int = 7) -> List[VideoScript]:
        """Get scripts generated in the last N days.
        
        Args:
            days: Number of days to look back
            
        Returns:
            List of recent scripts
        """
        try:
            recent_scripts = []
            cutoff_date = datetime.now().timestamp() - (days * 24 * 60 * 60)
            
            for script_file in self.scripts_dir.glob("*.json"):
                if script_file.stat().st_mtime > cutoff_date:
                    script = self.load_script(str(script_file))
                    if script:
                        recent_scripts.append(script)
            
            logger.info(f"Found {len(recent_scripts)} scripts from the last {days} days")
            return recent_scripts
            
        except Exception as e:
            logger.error(f"Error getting recent scripts: {e}")
            return []
    
    def get_script_statistics(self) -> Dict[str, Any]:
        """Get statistics about generated scripts.
        
        Returns:
            Dictionary with script statistics
        """
        try:
            script_files = list(self.scripts_dir.glob("*.json"))
            
            if not script_files:
                return {
                    "total_scripts": 0,
                    "average_duration": 0,
                    "average_word_count": 0,
                    "average_seo_score": 0,
                    "average_engagement_score": 0
                }
            
            total_duration = 0
            total_word_count = 0
            total_seo_score = 0
            total_engagement_score = 0
            
            for script_file in script_files:
                script = self.load_script(str(script_file))
                if script:
                    total_duration += script.total_duration
                    total_word_count += script.word_count
                    total_seo_score += script.seo_score
                    total_engagement_score += script.engagement_score
            
            count = len(script_files)
            
            return {
                "total_scripts": count,
                "average_duration": total_duration / count if count > 0 else 0,
                "average_word_count": total_word_count / count if count > 0 else 0,
                "average_seo_score": total_seo_score / count if count > 0 else 0,
                "average_engagement_score": total_engagement_score / count if count > 0 else 0
            }
            
        except Exception as e:
            logger.error(f"Error getting script statistics: {e}")
            return {}
    
    def optimize_script(self, script: VideoScript) -> VideoScript:
        """Optimize an existing script for better performance.
        
        Args:
            script: Script to optimize
            
        Returns:
            Optimized script
        """
        try:
            logger.info(f"Optimizing script: {script.title}")
            
            # Re-run optimization through OpenAI service
            optimized_script = self.openai_service._optimize_script(
                script, script.title, self.content_config.get("niche", "self-improvement")
            )
            
            logger.info("Script optimization completed")
            return optimized_script
            
        except Exception as e:
            logger.error(f"Error optimizing script: {e}")
            return script
    
    def validate_script(self, script: VideoScript) -> Dict[str, Any]:
        """Validate a script for quality and completeness.
        
        Args:
            script: Script to validate
            
        Returns:
            Validation results
        """
        validation_results = {
            "is_valid": True,
            "issues": [],
            "warnings": [],
            "scores": {
                "completeness": 0.0,
                "quality": 0.0,
                "seo": script.seo_score,
                "engagement": script.engagement_score
            }
        }
        
        try:
            # Check completeness
            completeness_score = 0.0
            
            if script.hook.content and len(script.hook.content) > 20:
                completeness_score += 0.2
            else:
                validation_results["issues"].append("Hook is too short or missing")
            
            if script.introduction.content and len(script.introduction.content) > 50:
                completeness_score += 0.2
            else:
                validation_results["issues"].append("Introduction is too short or missing")
            
            if script.main_content and len(script.main_content) > 0:
                completeness_score += 0.3
                for section in script.main_content:
                    if len(section.content) > 100:
                        completeness_score += 0.1
            else:
                validation_results["issues"].append("Main content is missing or too short")
            
            if script.conclusion.content and len(script.conclusion.content) > 30:
                completeness_score += 0.2
            else:
                validation_results["issues"].append("Conclusion is too short or missing")
            
            if script.outro.content and len(script.outro.content) > 20:
                completeness_score += 0.1
            else:
                validation_results["warnings"].append("Outro could be more engaging")
            
            validation_results["scores"]["completeness"] = min(completeness_score, 1.0)
            
            # Check quality
            quality_score = 0.0
            
            if script.word_count > 500:
                quality_score += 0.3
            else:
                validation_results["warnings"].append("Script might be too short")
            
            if script.total_duration > 300:  # 5 minutes
                quality_score += 0.3
            else:
                validation_results["warnings"].append("Video might be too short")
            
            if len(script.keywords) > 5:
                quality_score += 0.2
            else:
                validation_results["warnings"].append("Could use more keywords")
            
            if script.seo_score > 0.6:
                quality_score += 0.2
            else:
                validation_results["warnings"].append("SEO score could be improved")
            
            validation_results["scores"]["quality"] = min(quality_score, 1.0)
            
            # Overall validation
            if validation_results["issues"]:
                validation_results["is_valid"] = False
            
            logger.info(f"Script validation completed: {validation_results['is_valid']}")
            return validation_results
            
        except Exception as e:
            logger.error(f"Error validating script: {e}")
            validation_results["is_valid"] = False
            validation_results["issues"].append(f"Validation error: {str(e)}")
            return validation_results
