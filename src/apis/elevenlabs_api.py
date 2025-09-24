"""
ElevenLabs API Integration
Handles voice synthesis and audio generation for video scripts.
"""

import os
import time
import requests
from typing import Optional, Dict, Any, List
from pathlib import Path
from loguru import logger

from ..core.config_manager import config


class ElevenLabsAPI:
    """ElevenLabs API client for voice synthesis."""
    
    def __init__(self):
        """Initialize ElevenLabs API client."""
        self.elevenlabs_config = config.get_elevenlabs_config()
        self.api_key = self.elevenlabs_config.get("api_key")
        self.voice_id = self.elevenlabs_config.get("voice_id")
        self.model = self.elevenlabs_config.get("model", "eleven_multilingual_v2")
        self.stability = self.elevenlabs_config.get("stability", 0.5)
        self.similarity_boost = self.elevenlabs_config.get("similarity_boost", 0.5)
        
        self.base_url = "https://api.elevenlabs.io/v1"
        self.headers = {
            "Accept": "audio/mpeg",
            "Content-Type": "application/json",
            "xi-api-key": self.api_key
        }
        
        # Create voiceovers directory if it doesn't exist
        self.voiceovers_dir = Path("data/voiceovers")
        self.voiceovers_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info("ElevenLabs API client initialized")
    
    def synthesize_speech(self, 
                         text: str, 
                         output_filename: Optional[str] = None,
                         voice_id: Optional[str] = None,
                         model: Optional[str] = None,
                         stability: Optional[float] = None,
                         similarity_boost: Optional[float] = None) -> Optional[str]:
        """Synthesize speech from text using ElevenLabs API.
        
        Args:
            text: Text to convert to speech
            output_filename: Optional output filename
            voice_id: Optional voice ID (uses default if not provided)
            model: Optional model (uses default if not provided)
            stability: Optional stability setting (uses default if not provided)
            similarity_boost: Optional similarity boost (uses default if not provided)
            
        Returns:
            Path to generated audio file or None if failed
        """
        if not self.api_key:
            logger.error("ElevenLabs API key not found")
            return None
        
        try:
            # Use provided parameters or defaults
            voice_id = voice_id or self.voice_id
            model = model or self.model
            stability = stability if stability is not None else self.stability
            similarity_boost = similarity_boost if similarity_boost is not None else self.similarity_boost
            
            if not voice_id:
                logger.error("Voice ID not specified")
                return None
            
            # Generate filename if not provided
            if not output_filename:
                timestamp = time.strftime("%Y%m%d_%H%M%S")
                output_filename = f"voiceover_{timestamp}.mp3"
            
            # Ensure filename has .mp3 extension
            if not output_filename.endswith('.mp3'):
                output_filename += '.mp3'
            
            output_path = self.voiceovers_dir / output_filename
            
            # Prepare request data
            data = {
                "text": text,
                "model_id": model,
                "voice_settings": {
                    "stability": stability,
                    "similarity_boost": similarity_boost
                }
            }
            
            # Make API request
            url = f"{self.base_url}/text-to-speech/{voice_id}"
            
            logger.info(f"Synthesizing speech for {len(text)} characters")
            response = requests.post(url, json=data, headers=self.headers)
            
            if response.status_code == 200:
                # Save audio file
                with open(output_path, 'wb') as f:
                    f.write(response.content)
                
                logger.info(f"Speech synthesized successfully: {output_path}")
                return str(output_path)
            else:
                logger.error(f"ElevenLabs API error: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"Error synthesizing speech: {e}")
            return None
    
    def synthesize_script(self, 
                         script_content: str, 
                         output_filename: Optional[str] = None,
                         chunk_size: int = 1000) -> Optional[str]:
        """Synthesize speech for a complete script, handling long texts.
        
        Args:
            script_content: Complete script text
            output_filename: Optional output filename
            chunk_size: Maximum characters per chunk
            
        Returns:
            Path to generated audio file or None if failed
        """
        try:
            # Split text into chunks if it's too long
            chunks = self._split_text_into_chunks(script_content, chunk_size)
            
            if len(chunks) == 1:
                # Single chunk - use regular synthesis
                return self.synthesize_speech(script_content, output_filename)
            
            # Multiple chunks - synthesize and combine
            logger.info(f"Synthesizing script in {len(chunks)} chunks")
            
            audio_files = []
            for i, chunk in enumerate(chunks):
                chunk_filename = f"chunk_{i:03d}.mp3"
                chunk_path = self.synthesize_speech(chunk, chunk_filename)
                
                if chunk_path:
                    audio_files.append(chunk_path)
                else:
                    logger.error(f"Failed to synthesize chunk {i}")
                    # Clean up partial files
                    for file_path in audio_files:
                        try:
                            os.remove(file_path)
                        except:
                            pass
                    return None
                
                # Add small delay between chunks to avoid rate limiting
                time.sleep(1)
            
            # Combine audio files
            if output_filename:
                if not output_filename.endswith('.mp3'):
                    output_filename += '.mp3'
                output_path = self.voiceovers_dir / output_filename
            else:
                timestamp = time.strftime("%Y%m%d_%H%M%S")
                output_path = self.voiceovers_dir / f"script_voiceover_{timestamp}.mp3"
            
            combined_path = self._combine_audio_files(audio_files, str(output_path))
            
            # Clean up chunk files
            for file_path in audio_files:
                try:
                    os.remove(file_path)
                except:
                    pass
            
            if combined_path:
                logger.info(f"Script synthesized successfully: {combined_path}")
                return combined_path
            else:
                logger.error("Failed to combine audio chunks")
                return None
                
        except Exception as e:
            logger.error(f"Error synthesizing script: {e}")
            return None
    
    def _split_text_into_chunks(self, text: str, chunk_size: int) -> List[str]:
        """Split text into chunks for processing.
        
        Args:
            text: Text to split
            chunk_size: Maximum characters per chunk
            
        Returns:
            List of text chunks
        """
        if len(text) <= chunk_size:
            return [text]
        
        chunks = []
        current_chunk = ""
        
        # Split by sentences first, then by words if needed
        sentences = text.split('. ')
        
        for sentence in sentences:
            # Add period back if it's not the last sentence
            if sentence != sentences[-1]:
                sentence += '. '
            
            if len(current_chunk + sentence) <= chunk_size:
                current_chunk += sentence
            else:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                    current_chunk = sentence
                else:
                    # Sentence is too long, split by words
                    words = sentence.split()
                    word_chunk = ""
                    
                    for word in words:
                        if len(word_chunk + word + " ") <= chunk_size:
                            word_chunk += word + " "
                        else:
                            if word_chunk:
                                chunks.append(word_chunk.strip())
                                word_chunk = word + " "
                            else:
                                # Single word is too long, truncate
                                chunks.append(word[:chunk_size])
        
        if current_chunk:
            chunks.append(current_chunk.strip())
        
        return chunks
    
    def _combine_audio_files(self, audio_files: List[str], output_path: str) -> Optional[str]:
        """Combine multiple audio files into one.
        
        Args:
            audio_files: List of audio file paths
            output_path: Output file path
            
        Returns:
            Path to combined file or None if failed
        """
        try:
            from pydub import AudioSegment
            
            combined = AudioSegment.empty()
            
            for audio_file in audio_files:
                audio = AudioSegment.from_mp3(audio_file)
                combined += audio
                
                # Add small pause between chunks
                silence = AudioSegment.silent(duration=200)  # 200ms pause
                combined += silence
            
            # Export combined audio
            combined.export(output_path, format="mp3")
            
            logger.info(f"Combined {len(audio_files)} audio files into {output_path}")
            return output_path
            
        except ImportError:
            logger.error("pydub not available for audio combination")
            return None
        except Exception as e:
            logger.error(f"Error combining audio files: {e}")
            return None
    
    def get_available_voices(self) -> List[Dict[str, Any]]:
        """Get list of available voices.
        
        Returns:
            List of voice information
        """
        if not self.api_key:
            logger.error("ElevenLabs API key not found")
            return []
        
        try:
            url = f"{self.base_url}/voices"
            response = requests.get(url, headers=self.headers)
            
            if response.status_code == 200:
                voices_data = response.json()
                voices = []
                
                for voice in voices_data.get("voices", []):
                    voice_info = {
                        "voice_id": voice["voice_id"],
                        "name": voice["name"],
                        "category": voice.get("category", "unknown"),
                        "description": voice.get("description", ""),
                        "labels": voice.get("labels", {}),
                        "preview_url": voice.get("preview_url", "")
                    }
                    voices.append(voice_info)
                
                logger.info(f"Retrieved {len(voices)} available voices")
                return voices
            else:
                logger.error(f"Error getting voices: {response.status_code} - {response.text}")
                return []
                
        except Exception as e:
            logger.error(f"Error getting available voices: {e}")
            return []
    
    def get_voice_info(self, voice_id: str) -> Optional[Dict[str, Any]]:
        """Get information about a specific voice.
        
        Args:
            voice_id: Voice ID to get information for
            
        Returns:
            Voice information or None if failed
        """
        if not self.api_key:
            logger.error("ElevenLabs API key not found")
            return None
        
        try:
            url = f"{self.base_url}/voices/{voice_id}"
            response = requests.get(url, headers=self.headers)
            
            if response.status_code == 200:
                voice_data = response.json()
                voice_info = {
                    "voice_id": voice_data["voice_id"],
                    "name": voice_data["name"],
                    "category": voice_data.get("category", "unknown"),
                    "description": voice_data.get("description", ""),
                    "labels": voice_data.get("labels", {}),
                    "preview_url": voice_data.get("preview_url", "")
                }
                
                logger.info(f"Retrieved voice info for: {voice_info['name']}")
                return voice_info
            else:
                logger.error(f"Error getting voice info: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"Error getting voice info: {e}")
            return None
    
    def get_user_info(self) -> Optional[Dict[str, Any]]:
        """Get user account information.
        
        Returns:
            User information or None if failed
        """
        if not self.api_key:
            logger.error("ElevenLabs API key not found")
            return None
        
        try:
            url = f"{self.base_url}/user"
            response = requests.get(url, headers=self.headers)
            
            if response.status_code == 200:
                user_data = response.json()
                user_info = {
                    "subscription": user_data.get("subscription", {}),
                    "is_new_user": user_data.get("is_new_user", False),
                    "xi_api_key": user_data.get("xi_api_key", ""),
                    "can_use_delayed_payment_methods": user_data.get("can_use_delayed_payment_methods", False),
                    "is_subscribed": user_data.get("is_subscribed", False)
                }
                
                logger.info("Retrieved user information")
                return user_info
            else:
                logger.error(f"Error getting user info: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"Error getting user info: {e}")
            return None
    
    def get_usage_info(self) -> Optional[Dict[str, Any]]:
        """Get usage information for the current month.
        
        Returns:
            Usage information or None if failed
        """
        if not self.api_key:
            logger.error("ElevenLabs API key not found")
            return None
        
        try:
            url = f"{self.base_url}/user/usage"
            response = requests.get(url, headers=self.headers)
            
            if response.status_code == 200:
                usage_data = response.json()
                usage_info = {
                    "characters": usage_data.get("characters", 0),
                    "characters_limit": usage_data.get("characters_limit", 0),
                    "can_extend_character_limit": usage_data.get("can_extend_character_limit", False),
                    "allowed_to_extend_character_limit": usage_data.get("allowed_to_extend_character_limit", False),
                    "next_character_reset_unix": usage_data.get("next_character_reset_unix", 0),
                    "voice_limit": usage_data.get("voice_limit", 0),
                    "max_voice_add_edits": usage_data.get("max_voice_add_edits", 0),
                    "voice_add_edit_counter": usage_data.get("voice_add_edit_counter", 0),
                    "professional_voice_limit": usage_data.get("professional_voice_limit", 0),
                    "can_extend_voice_limit": usage_data.get("can_extend_voice_limit", False),
                    "can_use_instant_voice_cloning": usage_data.get("can_use_instant_voice_cloning", False),
                    "can_use_professional_voice_cloning": usage_data.get("can_use_professional_voice_cloning", False)
                }
                
                logger.info("Retrieved usage information")
                return usage_info
            else:
                logger.error(f"Error getting usage info: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"Error getting usage info: {e}")
            return None
    
    def test_connection(self) -> bool:
        """Test connection to ElevenLabs API.
        
        Returns:
            True if connection is successful, False otherwise
        """
        try:
            user_info = self.get_user_info()
            return user_info is not None
        except Exception as e:
            logger.error(f"Connection test failed: {e}")
            return False
    
    def is_available(self) -> bool:
        """Check if ElevenLabs service is available.
        
        Returns:
            True if service is available, False otherwise
        """
        return self.api_key is not None and self.voice_id is not None
    
    def get_audio_duration(self, audio_file_path: str) -> Optional[float]:
        """Get duration of an audio file in seconds.
        
        Args:
            audio_file_path: Path to audio file
            
        Returns:
            Duration in seconds or None if failed
        """
        try:
            from pydub import AudioSegment
            
            audio = AudioSegment.from_mp3(audio_file_path)
            duration_seconds = len(audio) / 1000.0  # Convert from milliseconds
            
            return duration_seconds
            
        except ImportError:
            logger.error("pydub not available for audio duration calculation")
            return None
        except Exception as e:
            logger.error(f"Error getting audio duration: {e}")
            return None
    
    def optimize_audio_settings(self, text: str) -> Dict[str, float]:
        """Optimize audio settings based on text content.
        
        Args:
            text: Text content to analyze
            
        Returns:
            Optimized settings dictionary
        """
        # Simple optimization based on text characteristics
        text_length = len(text)
        word_count = len(text.split())
        
        # Adjust stability based on text length
        if text_length < 500:
            stability = 0.6  # Higher stability for short texts
        elif text_length < 1500:
            stability = 0.5  # Default stability
        else:
            stability = 0.4  # Lower stability for long texts
        
        # Adjust similarity boost based on content type
        if any(word in text.lower() for word in ['story', 'narrative', 'tale']):
            similarity_boost = 0.6  # Higher for storytelling
        elif any(word in text.lower() for word in ['technical', 'data', 'analysis']):
            similarity_boost = 0.4  # Lower for technical content
        else:
            similarity_boost = 0.5  # Default
        
        return {
            "stability": stability,
            "similarity_boost": similarity_boost
        }
