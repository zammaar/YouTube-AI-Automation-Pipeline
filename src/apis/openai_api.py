"""
OpenAI API Integration
Handles script generation, content optimization, and AI-powered content creation.
"""

import json
import time
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from loguru import logger
import openai
from openai import OpenAI

from ..core.config_manager import config


@dataclass
class ScriptSection:
    """Represents a section of a video script."""
    title: str
    content: str
    duration_seconds: int
    keywords: List[str]


@dataclass
class VideoScript:
    """Represents a complete video script."""
    title: str
    description: str
    hook: ScriptSection
    introduction: ScriptSection
    main_content: List[ScriptSection]
    conclusion: ScriptSection
    outro: ScriptSection
    total_duration: int
    word_count: int
    keywords: List[str]
    seo_score: float
    engagement_score: float


class OpenAIService:
    """OpenAI API client for content generation."""
    
    def __init__(self):
        """Initialize OpenAI service."""
        self.openai_config = config.get_openai_config()
        self.client = None
        self._initialize_client()
    
    def _initialize_client(self) -> None:
        """Initialize OpenAI client."""
        try:
            api_key = self.openai_config.get("api_key")
            if not api_key:
                logger.error("OpenAI API key not found in configuration")
                return
            
            self.client = OpenAI(api_key=api_key)
            logger.info("OpenAI client initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize OpenAI client: {e}")
            self.client = None
    
    def generate_script(self, 
                       topic: str, 
                       target_audience: str = "adults 25-45",
                       video_length: str = "8-12 minutes",
                       niche: str = "self-improvement") -> Optional[VideoScript]:
        """Generate a complete video script for a given topic.
        
        Args:
            topic: The main topic for the video
            target_audience: Target audience description
            video_length: Desired video length
            niche: Content niche/category
            
        Returns:
            Generated video script or None if failed
        """
        if not self.client:
            logger.error("OpenAI client not initialized")
            return None
        
        try:
            logger.info(f"Generating script for topic: {topic}")
            
            # Generate the main script content
            script_content = self._generate_script_content(
                topic, target_audience, video_length, niche
            )
            
            if not script_content:
                return None
            
            # Parse and structure the script
            structured_script = self._parse_script_structure(script_content, topic)
            
            # Enhance with SEO and engagement optimization
            optimized_script = self._optimize_script(structured_script, topic, niche)
            
            logger.info(f"Script generated successfully: {optimized_script.title}")
            return optimized_script
            
        except Exception as e:
            logger.error(f"Error generating script: {e}")
            return None
    
    def _generate_script_content(self, 
                                topic: str, 
                                target_audience: str,
                                video_length: str,
                                niche: str) -> Optional[str]:
        """Generate the main script content using OpenAI."""
        try:
            prompt = self._create_script_prompt(topic, target_audience, video_length, niche)
            
            response = self.client.chat.completions.create(
                model=self.openai_config.get("model", "gpt-4"),
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert YouTube content creator specializing in engaging, educational videos. Create compelling scripts that maximize viewer engagement and retention."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=self.openai_config.get("temperature", 0.7),
                max_tokens=self.openai_config.get("max_tokens", 2000)
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            logger.error(f"Error generating script content: {e}")
            return None
    
    def _create_script_prompt(self, 
                             topic: str, 
                             target_audience: str,
                             video_length: str,
                             niche: str) -> str:
        """Create a detailed prompt for script generation."""
        return f"""
Create a compelling YouTube video script for the topic: "{topic}"

Target Audience: {target_audience}
Video Length: {video_length}
Niche: {niche}

Please structure the script with the following sections:

1. HOOK (0-15 seconds): Attention-grabbing opening that immediately captures interest
2. INTRODUCTION (15-60 seconds): Brief overview of what the video will cover and why it matters
3. MAIN CONTENT (60-80% of video): Break into 3-5 key points with clear explanations
4. CONCLUSION (Final 10-20%): Summarize key takeaways and actionable advice
5. OUTRO (Final 10-15 seconds): Call-to-action, subscribe reminder, and next video teaser

Requirements:
- Use conversational, engaging tone
- Include specific examples and actionable tips
- Add natural transitions between sections
- Include timestamps for each section
- Make it SEO-friendly with relevant keywords
- Ensure the content is valuable and educational
- Include a compelling call-to-action

Format the response as a structured script with clear section headers and timestamps.
"""
    
    def _parse_script_structure(self, script_content: str, topic: str) -> VideoScript:
        """Parse the generated script into structured sections."""
        try:
            lines = script_content.split('\n')
            sections = {}
            current_section = None
            current_content = []
            
            for line in lines:
                line = line.strip()
                if not line:
                    continue
                
                # Identify section headers
                if line.upper().startswith('HOOK'):
                    if current_section:
                        sections[current_section] = '\n'.join(current_content)
                    current_section = 'hook'
                    current_content = []
                elif line.upper().startswith('INTRODUCTION'):
                    if current_section:
                        sections[current_section] = '\n'.join(current_content)
                    current_section = 'introduction'
                    current_content = []
                elif line.upper().startswith('MAIN CONTENT') or line.upper().startswith('CONTENT'):
                    if current_section:
                        sections[current_section] = '\n'.join(current_content)
                    current_section = 'main_content'
                    current_content = []
                elif line.upper().startswith('CONCLUSION'):
                    if current_section:
                        sections[current_section] = '\n'.join(current_content)
                    current_section = 'conclusion'
                    current_content = []
                elif line.upper().startswith('OUTRO'):
                    if current_section:
                        sections[current_section] = '\n'.join(current_content)
                    current_section = 'outro'
                    current_content = []
                else:
                    current_content.append(line)
            
            # Add the last section
            if current_section:
                sections[current_section] = '\n'.join(current_content)
            
            # Create script sections
            hook = ScriptSection(
                title="Hook",
                content=sections.get('hook', ''),
                duration_seconds=15,
                keywords=self._extract_keywords(sections.get('hook', ''))
            )
            
            introduction = ScriptSection(
                title="Introduction",
                content=sections.get('introduction', ''),
                duration_seconds=45,
                keywords=self._extract_keywords(sections.get('introduction', ''))
            )
            
            # Parse main content into subsections
            main_content_text = sections.get('main_content', '')
            main_content_sections = self._parse_main_content(main_content_text)
            
            conclusion = ScriptSection(
                title="Conclusion",
                content=sections.get('conclusion', ''),
                duration_seconds=60,
                keywords=self._extract_keywords(sections.get('conclusion', ''))
            )
            
            outro = ScriptSection(
                title="Outro",
                content=sections.get('outro', ''),
                duration_seconds=15,
                keywords=self._extract_keywords(sections.get('outro', ''))
            )
            
            # Calculate total duration and word count
            total_duration = (hook.duration_seconds + introduction.duration_seconds + 
                            sum(section.duration_seconds for section in main_content_sections) +
                            conclusion.duration_seconds + outro.duration_seconds)
            
            all_content = (hook.content + introduction.content + 
                          ' '.join(section.content for section in main_content_sections) +
                          conclusion.content + outro.content)
            word_count = len(all_content.split())
            
            # Extract all keywords
            all_keywords = (hook.keywords + introduction.keywords + 
                           [keyword for section in main_content_sections for keyword in section.keywords] +
                           conclusion.keywords + outro.keywords)
            unique_keywords = list(set(all_keywords))
            
            return VideoScript(
                title=topic,
                description=f"Comprehensive guide on {topic}",
                hook=hook,
                introduction=introduction,
                main_content=main_content_sections,
                conclusion=conclusion,
                outro=outro,
                total_duration=total_duration,
                word_count=word_count,
                keywords=unique_keywords,
                seo_score=0.0,  # Will be calculated in optimization
                engagement_score=0.0  # Will be calculated in optimization
            )
            
        except Exception as e:
            logger.error(f"Error parsing script structure: {e}")
            # Return a basic script structure if parsing fails
            return self._create_fallback_script(topic, script_content)
    
    def _parse_main_content(self, content: str) -> List[ScriptSection]:
        """Parse main content into subsections."""
        sections = []
        lines = content.split('\n')
        current_section = None
        current_content = []
        section_number = 1
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Look for numbered points or bullet points
            if (line.startswith(f"{section_number}.") or 
                line.startswith(f"{section_number})") or
                line.startswith("•") or
                line.startswith("-")):
                
                if current_section:
                    sections.append(ScriptSection(
                        title=f"Point {section_number - 1}",
                        content='\n'.join(current_content),
                        duration_seconds=90,  # Default duration
                        keywords=self._extract_keywords('\n'.join(current_content))
                    ))
                
                current_section = line
                current_content = [line]
                section_number += 1
            else:
                current_content.append(line)
        
        # Add the last section
        if current_section:
            sections.append(ScriptSection(
                title=f"Point {section_number - 1}",
                content='\n'.join(current_content),
                duration_seconds=90,
                keywords=self._extract_keywords('\n'.join(current_content))
            ))
        
        # If no sections found, create one main section
        if not sections:
            sections.append(ScriptSection(
                title="Main Content",
                content=content,
                duration_seconds=300,  # 5 minutes default
                keywords=self._extract_keywords(content)
            ))
        
        return sections
    
    def _extract_keywords(self, text: str) -> List[str]:
        """Extract keywords from text."""
        # Simple keyword extraction - in production, use more sophisticated NLP
        words = text.lower().split()
        
        # Filter out common words
        stop_words = {
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
            'of', 'with', 'by', 'is', 'are', 'was', 'were', 'be', 'been', 'have',
            'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should',
            'may', 'might', 'can', 'this', 'that', 'these', 'those', 'i', 'you',
            'he', 'she', 'it', 'we', 'they', 'me', 'him', 'her', 'us', 'them',
            'so', 'if', 'when', 'where', 'why', 'how', 'what', 'who', 'which'
        }
        
        keywords = [word for word in words if word not in stop_words and len(word) > 2]
        
        # Remove duplicates and return top keywords
        unique_keywords = list(set(keywords))
        return unique_keywords[:10]
    
    def _create_fallback_script(self, topic: str, content: str) -> VideoScript:
        """Create a fallback script structure if parsing fails."""
        hook = ScriptSection(
            title="Hook",
            content=f"Today we're diving deep into {topic}...",
            duration_seconds=15,
            keywords=[topic]
        )
        
        introduction = ScriptSection(
            title="Introduction",
            content=f"In this video, we'll explore everything you need to know about {topic}.",
            duration_seconds=45,
            keywords=[topic]
        )
        
        main_content = ScriptSection(
            title="Main Content",
            content=content[:500] + "..." if len(content) > 500 else content,
            duration_seconds=300,
            keywords=self._extract_keywords(content)
        )
        
        conclusion = ScriptSection(
            title="Conclusion",
            content=f"To summarize, {topic} is an important topic that can help you...",
            duration_seconds=60,
            keywords=[topic]
        )
        
        outro = ScriptSection(
            title="Outro",
            content="If you found this helpful, don't forget to like and subscribe!",
            duration_seconds=15,
            keywords=[]
        )
        
        return VideoScript(
            title=topic,
            description=f"Guide on {topic}",
            hook=hook,
            introduction=introduction,
            main_content=[main_content],
            conclusion=conclusion,
            outro=outro,
            total_duration=435,
            word_count=len(content.split()),
            keywords=self._extract_keywords(content),
            seo_score=0.5,
            engagement_score=0.5
        )
    
    def _optimize_script(self, script: VideoScript, topic: str, niche: str) -> VideoScript:
        """Optimize script for SEO and engagement."""
        try:
            # Generate SEO-optimized title
            optimized_title = self._generate_seo_title(topic, niche)
            script.title = optimized_title
            
            # Generate SEO-optimized description
            optimized_description = self._generate_seo_description(script, topic, niche)
            script.description = optimized_description
            
            # Calculate SEO score
            script.seo_score = self._calculate_seo_score(script)
            
            # Calculate engagement score
            script.engagement_score = self._calculate_engagement_score(script)
            
            return script
            
        except Exception as e:
            logger.error(f"Error optimizing script: {e}")
            return script
    
    def _generate_seo_title(self, topic: str, niche: str) -> str:
        """Generate SEO-optimized title."""
        if not self.client:
            return f"How to {topic} - Complete Guide"
        
        try:
            prompt = f"""
Generate 5 SEO-optimized YouTube video titles for the topic: "{topic}" in the {niche} niche.

Requirements:
- Under 60 characters
- Include relevant keywords
- Compelling and click-worthy
- Include numbers or power words when appropriate
- Avoid clickbait

Return only the best title, no explanations.
"""
            
            response = self.client.chat.completions.create(
                model=self.openai_config.get("model", "gpt-4"),
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7,
                max_tokens=100
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            logger.error(f"Error generating SEO title: {e}")
            return f"How to {topic} - Complete Guide"
    
    def _generate_seo_description(self, script: VideoScript, topic: str, niche: str) -> str:
        """Generate SEO-optimized description."""
        if not self.client:
            return f"Learn everything about {topic} in this comprehensive guide."
        
        try:
            prompt = f"""
Generate a SEO-optimized YouTube video description for a video about "{topic}" in the {niche} niche.

Video details:
- Duration: {script.total_duration} seconds
- Main keywords: {', '.join(script.keywords[:5])}

Requirements:
- Include relevant keywords naturally
- Add timestamps for main sections
- Include a call-to-action
- Mention related topics
- Keep it engaging and informative

Return only the description, no explanations.
"""
            
            response = self.client.chat.completions.create(
                model=self.openai_config.get("model", "gpt-4"),
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7,
                max_tokens=500
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            logger.error(f"Error generating SEO description: {e}")
            return f"Learn everything about {topic} in this comprehensive guide."
    
    def _calculate_seo_score(self, script: VideoScript) -> float:
        """Calculate SEO score for the script."""
        score = 0.0
        
        # Title length (optimal: 40-60 characters)
        title_length = len(script.title)
        if 40 <= title_length <= 60:
            score += 0.3
        elif 30 <= title_length <= 70:
            score += 0.2
        
        # Keyword density in title
        title_keywords = sum(1 for keyword in script.keywords if keyword.lower() in script.title.lower())
        if title_keywords > 0:
            score += 0.2
        
        # Description length (optimal: 200-300 words)
        desc_words = len(script.description.split())
        if 200 <= desc_words <= 300:
            score += 0.2
        elif 150 <= desc_words <= 400:
            score += 0.1
        
        # Keyword usage in content
        content_text = ' '.join([section.content for section in script.main_content])
        keyword_usage = sum(content_text.lower().count(keyword.lower()) for keyword in script.keywords)
        if keyword_usage > 0:
            score += 0.3
        
        return min(score, 1.0)
    
    def _calculate_engagement_score(self, script: VideoScript) -> float:
        """Calculate engagement score for the script."""
        score = 0.0
        
        # Hook quality (should be compelling)
        if len(script.hook.content) > 50:
            score += 0.2
        
        # Call-to-action presence
        outro_text = script.outro.content.lower()
        if any(phrase in outro_text for phrase in ['subscribe', 'like', 'comment', 'share']):
            score += 0.2
        
        # Question usage (engages audience)
        content_text = ' '.join([section.content for section in script.main_content])
        if '?' in content_text:
            score += 0.1
        
        # Storytelling elements
        if any(word in content_text.lower() for word in ['story', 'example', 'imagine', 'picture']):
            score += 0.2
        
        # Action words
        action_words = ['learn', 'discover', 'master', 'achieve', 'transform', 'improve']
        if any(word in content_text.lower() for word in action_words):
            score += 0.2
        
        # Personal pronouns (creates connection)
        if any(word in content_text.lower() for word in ['you', 'your', 'we', 'us']):
            score += 0.1
        
        return min(score, 1.0)
    
    def save_script(self, script: VideoScript, filename: str) -> bool:
        """Save script to file.
        
        Args:
            script: Video script to save
            filename: Output filename
            
        Returns:
            True if successful, False otherwise
        """
        try:
            script_data = {
                'title': script.title,
                'description': script.description,
                'hook': {
                    'title': script.hook.title,
                    'content': script.hook.content,
                    'duration_seconds': script.hook.duration_seconds,
                    'keywords': script.hook.keywords
                },
                'introduction': {
                    'title': script.introduction.title,
                    'content': script.introduction.content,
                    'duration_seconds': script.introduction.duration_seconds,
                    'keywords': script.introduction.keywords
                },
                'main_content': [
                    {
                        'title': section.title,
                        'content': section.content,
                        'duration_seconds': section.duration_seconds,
                        'keywords': section.keywords
                    }
                    for section in script.main_content
                ],
                'conclusion': {
                    'title': script.conclusion.title,
                    'content': script.conclusion.content,
                    'duration_seconds': script.conclusion.duration_seconds,
                    'keywords': script.conclusion.keywords
                },
                'outro': {
                    'title': script.outro.title,
                    'content': script.outro.content,
                    'duration_seconds': script.outro.duration_seconds,
                    'keywords': script.outro.keywords
                },
                'total_duration': script.total_duration,
                'word_count': script.word_count,
                'keywords': script.keywords,
                'seo_score': script.seo_score,
                'engagement_score': script.engagement_score
            }
            
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(script_data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Script saved to {filename}")
            return True
            
        except Exception as e:
            logger.error(f"Error saving script: {e}")
            return False
    
    def is_available(self) -> bool:
        """Check if OpenAI service is available.
        
        Returns:
            True if service is available, False otherwise
        """
        return self.client is not None
