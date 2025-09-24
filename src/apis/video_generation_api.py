"""
Video Generation API Integration
Handles video assembly, thumbnail generation, and visual content creation.
"""

import os
import json
import requests
from typing import Dict, Any, Optional, List
from pathlib import Path
from loguru import logger
from PIL import Image, ImageDraw, ImageFont
import textwrap

from ..core.config_manager import config


class VideoGenerationAPI:
    """Handles video generation and thumbnail creation."""
    
    def __init__(self):
        """Initialize video generation API."""
        self.config = config
        self.branding_config = config.get_branding_config()
        self.content_config = config.get_content_config()
        
        # Create directories
        self.videos_dir = Path("data/videos")
        self.thumbnails_dir = Path("data/thumbnails")
        self.videos_dir.mkdir(parents=True, exist_ok=True)
        self.thumbnails_dir.mkdir(parents=True, exist_ok=True)
        
        # API configurations
        self.pictory_api_key = config.get("PICTORY_API_KEY")
        self.invideo_api_key = config.get("INVIDEO_API_KEY")
        self.midjourney_api_key = config.get("MIDJOURNEY_API_KEY")
        self.stable_diffusion_api_key = config.get("STABLE_DIFFUSION_API_KEY")
        
        logger.info("Video generation API initialized")
    
    def generate_thumbnail(self, 
                          title: str, 
                          description: str = "",
                          output_filename: Optional[str] = None,
                          style: str = "modern") -> Optional[str]:
        """Generate a thumbnail for a video.
        
        Args:
            title: Video title
            description: Video description
            output_filename: Optional output filename
            style: Thumbnail style (modern, bold, minimal, etc.)
            
        Returns:
            Path to generated thumbnail or None if failed
        """
        try:
            logger.info(f"Generating thumbnail for: {title}")
            
            # Generate filename if not provided
            if not output_filename:
                safe_title = "".join(c for c in title if c.isalnum() or c in (' ', '-', '_')).rstrip()
                safe_title = safe_title.replace(' ', '_')[:30]
                output_filename = f"thumbnail_{safe_title}.jpg"
            
            # Ensure filename has proper extension
            if not output_filename.endswith(('.jpg', '.jpeg', '.png')):
                output_filename += '.jpg'
            
            output_path = self.thumbnails_dir / output_filename
            
            # Try AI-generated thumbnail first, fallback to template-based
            if self.midjourney_api_key or self.stable_diffusion_api_key:
                ai_thumbnail = self._generate_ai_thumbnail(title, description, str(output_path), style)
                if ai_thumbnail:
                    return ai_thumbnail
            
            # Fallback to template-based thumbnail
            template_thumbnail = self._generate_template_thumbnail(title, description, str(output_path), style)
            if template_thumbnail:
                return template_thumbnail
            
            logger.error("Failed to generate thumbnail")
            return None
            
        except Exception as e:
            logger.error(f"Error generating thumbnail: {e}")
            return None
    
    def _generate_ai_thumbnail(self, 
                              title: str, 
                              description: str, 
                              output_path: str, 
                              style: str) -> Optional[str]:
        """Generate thumbnail using AI services."""
        try:
            # Try Stable Diffusion first
            if self.stable_diffusion_api_key:
                return self._generate_stable_diffusion_thumbnail(title, description, output_path, style)
            
            # Try MidJourney if available
            if self.midjourney_api_key:
                return self._generate_midjourney_thumbnail(title, description, output_path, style)
            
            return None
            
        except Exception as e:
            logger.error(f"Error generating AI thumbnail: {e}")
            return None
    
    def _generate_stable_diffusion_thumbnail(self, 
                                           title: str, 
                                           description: str, 
                                           output_path: str, 
                                           style: str) -> Optional[str]:
        """Generate thumbnail using Stable Diffusion API."""
        try:
            # Create prompt for thumbnail generation
            prompt = self._create_thumbnail_prompt(title, description, style)
            
            # Stable Diffusion API call (example - adjust based on actual API)
            api_url = "https://api.stability.ai/v1/generation/stable-diffusion-xl-1024-v1-0/text-to-image"
            
            headers = {
                "Authorization": f"Bearer {self.stable_diffusion_api_key}",
                "Content-Type": "application/json"
            }
            
            data = {
                "text_prompts": [
                    {
                        "text": prompt,
                        "weight": 1
                    }
                ],
                "cfg_scale": 7,
                "height": 720,
                "width": 1280,
                "samples": 1,
                "steps": 30
            }
            
            response = requests.post(api_url, headers=headers, json=data)
            
            if response.status_code == 200:
                result = response.json()
                
                # Save the generated image
                import base64
                image_data = base64.b64decode(result["artifacts"][0]["base64"])
                
                with open(output_path, "wb") as f:
                    f.write(image_data)
                
                # Add text overlay
                self._add_text_overlay(output_path, title)
                
                logger.info(f"Stable Diffusion thumbnail generated: {output_path}")
                return output_path
            else:
                logger.error(f"Stable Diffusion API error: {response.status_code}")
                return None
                
        except Exception as e:
            logger.error(f"Error generating Stable Diffusion thumbnail: {e}")
            return None
    
    def _generate_midjourney_thumbnail(self, 
                                     title: str, 
                                     description: str, 
                                     output_path: str, 
                                     style: str) -> Optional[str]:
        """Generate thumbnail using MidJourney API."""
        try:
            # Create prompt for MidJourney
            prompt = self._create_thumbnail_prompt(title, description, style)
            
            # MidJourney API call (example - adjust based on actual API)
            # Note: This is a simplified example - actual MidJourney API may differ
            
            logger.info(f"MidJourney prompt: {prompt}")
            # In a real implementation, you would make the API call here
            # For now, we'll fall back to template generation
            
            return None
            
        except Exception as e:
            logger.error(f"Error generating MidJourney thumbnail: {e}")
            return None
    
    def _generate_template_thumbnail(self, 
                                   title: str, 
                                   description: str, 
                                   output_path: str, 
                                   style: str) -> Optional[str]:
        """Generate thumbnail using template-based approach."""
        try:
            # Create thumbnail dimensions (YouTube standard: 1280x720)
            width, height = 1280, 720
            image = Image.new('RGB', (width, height), color='#1a1a1a')
            draw = ImageDraw.Draw(image)
            
            # Get colors from branding config
            colors = self.branding_config.get("color_scheme", ["#FF0000", "#00FF00", "#0000FF"])
            primary_color = colors[0] if colors else "#FF0000"
            secondary_color = colors[1] if len(colors) > 1 else "#FFFFFF"
            
            # Create background gradient or pattern
            self._create_background(draw, width, height, style, primary_color)
            
            # Add title text
            self._add_title_text(draw, title, width, height, primary_color, secondary_color)
            
            # Add channel branding if available
            channel_name = self.branding_config.get("channel_name", "")
            if channel_name:
                self._add_channel_branding(draw, channel_name, width, height, secondary_color)
            
            # Add visual elements based on style
            self._add_visual_elements(draw, width, height, style, primary_color)
            
            # Save the thumbnail
            image.save(output_path, 'JPEG', quality=95)
            
            logger.info(f"Template thumbnail generated: {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"Error generating template thumbnail: {e}")
            return None
    
    def _create_thumbnail_prompt(self, title: str, description: str, style: str) -> str:
        """Create a prompt for AI thumbnail generation."""
        niche = self.content_config.get("niche", "self-improvement")
        
        base_prompt = f"YouTube thumbnail for video titled '{title}'"
        
        if description:
            base_prompt += f" about {description}"
        
        base_prompt += f" in the {niche} niche"
        
        # Add style-specific elements
        style_prompts = {
            "modern": "modern design, clean, minimalist, bold typography, high contrast",
            "bold": "bold colors, dramatic lighting, eye-catching, vibrant",
            "minimal": "minimalist design, simple, clean, white space, elegant",
            "professional": "professional look, business style, corporate colors, clean",
            "energetic": "energetic, dynamic, action-oriented, bright colors, movement"
        }
        
        style_prompt = style_prompts.get(style, style_prompts["modern"])
        base_prompt += f", {style_prompt}"
        
        # Add technical requirements
        base_prompt += ", 1280x720 resolution, high quality, YouTube thumbnail style"
        
        return base_prompt
    
    def _create_background(self, draw, width: int, height: int, style: str, primary_color: str):
        """Create background for thumbnail."""
        try:
            if style == "gradient":
                # Create gradient background
                for y in range(height):
                    ratio = y / height
                    r = int(int(primary_color[1:3], 16) * (1 - ratio) + int(primary_color[1:3], 16) * ratio)
                    g = int(int(primary_color[3:5], 16) * (1 - ratio) + int(primary_color[3:5], 16) * ratio)
                    b = int(int(primary_color[5:7], 16) * (1 - ratio) + int(primary_color[5:7], 16) * ratio)
                    color = f"#{r:02x}{g:02x}{b:02x}"
                    draw.line([(0, y), (width, y)], fill=color)
            else:
                # Solid background
                draw.rectangle([0, 0, width, height], fill=primary_color)
                
        except Exception as e:
            logger.error(f"Error creating background: {e}")
            # Fallback to solid background
            draw.rectangle([0, 0, width, height], fill=primary_color)
    
    def _add_title_text(self, draw, title: str, width: int, height: int, primary_color: str, secondary_color: str):
        """Add title text to thumbnail."""
        try:
            # Try to load a font, fallback to default
            try:
                font_size = 60
                font = ImageFont.truetype("arial.ttf", font_size)
            except:
                font = ImageFont.load_default()
            
            # Wrap text to fit thumbnail
            max_chars_per_line = 20
            wrapped_title = textwrap.fill(title, width=max_chars_per_line)
            lines = wrapped_title.split('\n')
            
            # Calculate text position (centered)
            line_height = 70
            total_height = len(lines) * line_height
            start_y = (height - total_height) // 2
            
            # Add text with outline for better visibility
            for i, line in enumerate(lines):
                text_y = start_y + (i * line_height)
                
                # Draw text outline (black)
                for dx in [-2, -1, 0, 1, 2]:
                    for dy in [-2, -1, 0, 1, 2]:
                        if dx != 0 or dy != 0:
                            draw.text((width//2 + dx, text_y + dy), line, font=font, fill="black", anchor="mm")
                
                # Draw main text
                draw.text((width//2, text_y), line, font=font, fill=secondary_color, anchor="mm")
                
        except Exception as e:
            logger.error(f"Error adding title text: {e}")
    
    def _add_channel_branding(self, draw, channel_name: str, width: int, height: int, color: str):
        """Add channel branding to thumbnail."""
        try:
            try:
                font_size = 24
                font = ImageFont.truetype("arial.ttf", font_size)
            except:
                font = ImageFont.load_default()
            
            # Add channel name at bottom
            text = f"@{channel_name}"
            draw.text((width - 20, height - 20), text, font=font, fill=color, anchor="rs")
            
        except Exception as e:
            logger.error(f"Error adding channel branding: {e}")
    
    def _add_visual_elements(self, draw, width: int, height: int, style: str, color: str):
        """Add visual elements to thumbnail."""
        try:
            if style == "energetic":
                # Add some dynamic shapes
                draw.ellipse([width//4, height//4, width//4 + 100, height//4 + 100], outline=color, width=5)
                draw.ellipse([3*width//4 - 100, 3*height//4 - 100, 3*width//4, 3*height//4], outline=color, width=5)
            elif style == "modern":
                # Add geometric shapes
                draw.rectangle([50, 50, 150, 150], outline=color, width=3)
                draw.rectangle([width - 150, height - 150, width - 50, height - 50], outline=color, width=3)
                
        except Exception as e:
            logger.error(f"Error adding visual elements: {e}")
    
    def _add_text_overlay(self, image_path: str, title: str):
        """Add text overlay to an existing image."""
        try:
            # Open the image
            image = Image.open(image_path)
            draw = ImageDraw.Draw(image)
            
            width, height = image.size
            
            # Add title text overlay
            try:
                font_size = 60
                font = ImageFont.truetype("arial.ttf", font_size)
            except:
                font = ImageFont.load_default()
            
            # Wrap text
            max_chars_per_line = 20
            wrapped_title = textwrap.fill(title, width=max_chars_per_line)
            lines = wrapped_title.split('\n')
            
            # Calculate position
            line_height = 70
            total_height = len(lines) * line_height
            start_y = (height - total_height) // 2
            
            # Add text with outline
            for i, line in enumerate(lines):
                text_y = start_y + (i * line_height)
                
                # Draw outline
                for dx in [-2, -1, 0, 1, 2]:
                    for dy in [-2, -1, 0, 1, 2]:
                        if dx != 0 or dy != 0:
                            draw.text((width//2 + dx, text_y + dy), line, font=font, fill="black", anchor="mm")
                
                # Draw main text
                draw.text((width//2, text_y), line, font=font, fill="white", anchor="mm")
            
            # Save the modified image
            image.save(image_path, 'JPEG', quality=95)
            
        except Exception as e:
            logger.error(f"Error adding text overlay: {e}")
    
    def generate_video(self, 
                      script_content: str,
                      audio_path: str,
                      thumbnail_path: str,
                      output_filename: Optional[str] = None) -> Optional[str]:
        """Generate a complete video from script, audio, and thumbnail.
        
        Args:
            script_content: Video script content
            audio_path: Path to audio file
            thumbnail_path: Path to thumbnail image
            output_filename: Optional output filename
            
        Returns:
            Path to generated video or None if failed
        """
        try:
            logger.info("Generating video from components")
            
            # Generate filename if not provided
            if not output_filename:
                output_filename = f"video_{int(time.time())}.mp4"
            
            if not output_filename.endswith('.mp4'):
                output_filename += '.mp4'
            
            output_path = self.videos_dir / output_filename
            
            # Try AI video generation first
            if self.pictory_api_key or self.invideo_api_key:
                ai_video = self._generate_ai_video(script_content, audio_path, thumbnail_path, str(output_path))
                if ai_video:
                    return ai_video
            
            # Fallback to template-based video generation
            template_video = self._generate_template_video(script_content, audio_path, thumbnail_path, str(output_path))
            if template_video:
                return template_video
            
            logger.error("Failed to generate video")
            return None
            
        except Exception as e:
            logger.error(f"Error generating video: {e}")
            return None
    
    def _generate_ai_video(self, 
                          script_content: str,
                          audio_path: str,
                          thumbnail_path: str,
                          output_path: str) -> Optional[str]:
        """Generate video using AI services like Pictory or InVideo."""
        try:
            # Try Pictory first
            if self.pictory_api_key:
                return self._generate_pictory_video(script_content, audio_path, thumbnail_path, output_path)
            
            # Try InVideo
            if self.invideo_api_key:
                return self._generate_invideo_video(script_content, audio_path, thumbnail_path, output_path)
            
            return None
            
        except Exception as e:
            logger.error(f"Error generating AI video: {e}")
            return None
    
    def _generate_pictory_video(self, 
                               script_content: str,
                               audio_path: str,
                               thumbnail_path: str,
                               output_path: str) -> Optional[str]:
        """Generate video using Pictory API."""
        try:
            # Pictory API implementation (example - adjust based on actual API)
            api_url = "https://api.pictory.ai/v1/videos"
            
            headers = {
                "Authorization": f"Bearer {self.pictory_api_key}",
                "Content-Type": "application/json"
            }
            
            data = {
                "script": script_content,
                "audio_file": audio_path,
                "thumbnail": thumbnail_path,
                "settings": {
                    "style": "modern",
                    "duration": "auto",
                    "quality": "high"
                }
            }
            
            response = requests.post(api_url, headers=headers, json=data)
            
            if response.status_code == 200:
                result = response.json()
                video_url = result.get("video_url")
                
                if video_url:
                    # Download the generated video
                    video_response = requests.get(video_url)
                    if video_response.status_code == 200:
                        with open(output_path, "wb") as f:
                            f.write(video_response.content)
                        
                        logger.info(f"Pictory video generated: {output_path}")
                        return output_path
            
            logger.error(f"Pictory API error: {response.status_code}")
            return None
            
        except Exception as e:
            logger.error(f"Error generating Pictory video: {e}")
            return None
    
    def _generate_invideo_video(self, 
                               script_content: str,
                               audio_path: str,
                               thumbnail_path: str,
                               output_path: str) -> Optional[str]:
        """Generate video using InVideo API."""
        try:
            # InVideo API implementation (example - adjust based on actual API)
            api_url = "https://api.invideo.io/v1/videos"
            
            headers = {
                "Authorization": f"Bearer {self.invideo_api_key}",
                "Content-Type": "application/json"
            }
            
            data = {
                "script": script_content,
                "audio": audio_path,
                "thumbnail": thumbnail_path,
                "template": "modern",
                "settings": {
                    "resolution": "1080p",
                    "fps": 30
                }
            }
            
            response = requests.post(api_url, headers=headers, json=data)
            
            if response.status_code == 200:
                result = response.json()
                video_url = result.get("download_url")
                
                if video_url:
                    # Download the generated video
                    video_response = requests.get(video_url)
                    if video_response.status_code == 200:
                        with open(output_path, "wb") as f:
                            f.write(video_response.content)
                        
                        logger.info(f"InVideo video generated: {output_path}")
                        return output_path
            
            logger.error(f"InVideo API error: {response.status_code}")
            return None
            
        except Exception as e:
            logger.error(f"Error generating InVideo video: {e}")
            return None
    
    def _generate_template_video(self, 
                                script_content: str,
                                audio_path: str,
                                thumbnail_path: str,
                                output_path: str) -> Optional[str]:
        """Generate video using template-based approach with MoviePy."""
        try:
            from moviepy.editor import (
                VideoFileClip, AudioFileClip, ImageClip, 
                CompositeVideoClip, TextClip, concatenate_videoclips
            )
            
            # Load audio
            audio = AudioFileClip(audio_path)
            duration = audio.duration
            
            # Create video from thumbnail image
            thumbnail = ImageClip(thumbnail_path, duration=duration)
            
            # Resize thumbnail to video dimensions
            thumbnail = thumbnail.resize((1920, 1080))
            
            # Add text overlays for key points
            text_clips = self._create_text_clips(script_content, duration)
            
            # Combine all clips
            video_clips = [thumbnail] + text_clips
            final_video = CompositeVideoClip(video_clips)
            
            # Set audio
            final_video = final_video.set_audio(audio)
            
            # Write video file
            final_video.write_videofile(
                output_path,
                fps=30,
                codec='libx264',
                audio_codec='aac',
                temp_audiofile='temp-audio.m4a',
                remove_temp=True
            )
            
            # Clean up
            thumbnail.close()
            audio.close()
            final_video.close()
            
            logger.info(f"Template video generated: {output_path}")
            return output_path
            
        except ImportError:
            logger.error("MoviePy not available for video generation")
            return None
        except Exception as e:
            logger.error(f"Error generating template video: {e}")
            return None
    
    def _create_text_clips(self, script_content: str, duration: float) -> List:
        """Create text clips for video overlay."""
        try:
            from moviepy.editor import TextClip
            
            text_clips = []
            
            # Split script into sections and create text clips
            sections = script_content.split('\n\n')
            section_duration = duration / len(sections) if sections else duration
            
            for i, section in enumerate(sections[:5]):  # Limit to 5 sections
                if section.strip():
                    start_time = i * section_duration
                    end_time = min((i + 1) * section_duration, duration)
                    
                    # Create text clip
                    text_clip = TextClip(
                        section[:100] + "..." if len(section) > 100 else section,
                        fontsize=50,
                        color='white',
                        font='Arial-Bold',
                        stroke_color='black',
                        stroke_width=2
                    ).set_position('center').set_start(start_time).set_end(end_time)
                    
                    text_clips.append(text_clip)
            
            return text_clips
            
        except Exception as e:
            logger.error(f"Error creating text clips: {e}")
            return []
    
    def is_available(self) -> bool:
        """Check if video generation is available.
        
        Returns:
            True if available, False otherwise
        """
        return bool(self.pictory_api_key or self.invideo_api_key or self.midjourney_api_key or self.stable_diffusion_api_key)
