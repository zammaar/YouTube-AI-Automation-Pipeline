"""
Topic Research Module
Handles automated topic discovery, trend analysis, and content idea generation.
"""

import json
import time
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from loguru import logger
import requests
from bs4 import BeautifulSoup

from .config_manager import config
from ..apis.youtube_api import YouTubeAPI


@dataclass
class Topic:
    """Represents a video topic with metadata."""
    title: str
    description: str
    keywords: List[str]
    category: str
    difficulty: str  # easy, medium, hard
    potential_views: int
    competition_level: str  # low, medium, high
    trending_score: float
    source: str
    created_at: datetime
    metadata: Dict[str, Any]


class TopicResearch:
    """Handles automated topic research and trend analysis."""
    
    def __init__(self):
        """Initialize topic research module."""
        self.youtube_api = YouTubeAPI()
        self.content_config = config.get_content_config()
        self.niche = self.content_config.get("niche", "self-improvement")
        self.target_audience = self.content_config.get("target_audience", "adults 25-45")
        
        # Topic sources and weights
        self.source_weights = {
            "youtube_trending": 0.4,
            "youtube_search": 0.3,
            "google_trends": 0.2,
            "social_media": 0.1
        }
        
        logger.info("Topic research module initialized")
    
    def discover_trending_topics(self, max_topics: int = 20) -> List[Topic]:
        """Discover trending topics from multiple sources.
        
        Args:
            max_topics: Maximum number of topics to discover
            
        Returns:
            List of discovered topics
        """
        logger.info("Starting topic discovery process")
        
        all_topics = []
        
        # Get topics from YouTube trending
        youtube_trending = self._get_youtube_trending_topics()
        all_topics.extend(youtube_trending)
        
        # Get topics from YouTube search
        youtube_search = self._get_youtube_search_topics()
        all_topics.extend(youtube_search)
        
        # Get topics from Google Trends
        google_trends = self._get_google_trends_topics()
        all_topics.extend(google_trends)
        
        # Get topics from social media
        social_media = self._get_social_media_topics()
        all_topics.extend(social_media)
        
        # Score and rank topics
        scored_topics = self._score_topics(all_topics)
        
        # Filter and deduplicate
        filtered_topics = self._filter_topics(scored_topics)
        
        # Sort by trending score and return top topics
        sorted_topics = sorted(filtered_topics, key=lambda x: x.trending_score, reverse=True)
        
        logger.info(f"Discovered {len(sorted_topics)} topics, returning top {max_topics}")
        return sorted_topics[:max_topics]
    
    def _get_youtube_trending_topics(self) -> List[Topic]:
        """Get trending topics from YouTube."""
        logger.info("Analyzing YouTube trending videos")
        
        topics = []
        try:
            # Get trending videos
            trending_videos = self.youtube_api.get_trending_videos(max_results=50)
            
            for video in trending_videos:
                # Extract keywords from title and description
                keywords = self._extract_keywords(video['title'] + " " + video['description'])
                
                # Calculate trending score based on views, likes, and recency
                trending_score = self._calculate_trending_score(video)
                
                topic = Topic(
                    title=self._generate_topic_title(video['title']),
                    description=f"Trending topic based on: {video['title']}",
                    keywords=keywords,
                    category=self._categorize_topic(video['title']),
                    difficulty="medium",
                    potential_views=video['view_count'],
                    competition_level=self._assess_competition(video),
                    trending_score=trending_score * self.source_weights["youtube_trending"],
                    source="youtube_trending",
                    created_at=datetime.now(),
                    metadata={
                        "original_video_id": video['video_id'],
                        "original_title": video['title'],
                        "channel": video['channel_title'],
                        "views": video['view_count'],
                        "likes": video['like_count']
                    }
                )
                topics.append(topic)
                
        except Exception as e:
            logger.error(f"Error getting YouTube trending topics: {e}")
        
        logger.info(f"Found {len(topics)} trending topics from YouTube")
        return topics
    
    def _get_youtube_search_topics(self) -> List[Topic]:
        """Get topics from YouTube search results."""
        logger.info("Analyzing YouTube search results")
        
        topics = []
        try:
            # Search for niche-related content
            search_queries = [
                f"{self.niche} tips",
                f"{self.niche} guide",
                f"how to {self.niche}",
                f"{self.niche} for beginners",
                f"best {self.niche}",
                f"{self.niche} mistakes",
                f"{self.niche} success"
            ]
            
            for query in search_queries:
                search_results = self.youtube_api.search_videos(query, max_results=10)
                
                for video in search_results:
                    keywords = self._extract_keywords(video['title'] + " " + video['description'])
                    
                    topic = Topic(
                        title=self._generate_topic_title(video['title']),
                        description=f"Popular search topic: {video['title']}",
                        keywords=keywords,
                        category=self._categorize_topic(video['title']),
                        difficulty="medium",
                        potential_views=0,  # Would need to get from video details
                        competition_level="medium",
                        trending_score=0.5 * self.source_weights["youtube_search"],
                        source="youtube_search",
                        created_at=datetime.now(),
                        metadata={
                            "search_query": query,
                            "original_video_id": video['video_id'],
                            "original_title": video['title']
                        }
                    )
                    topics.append(topic)
                    
        except Exception as e:
            logger.error(f"Error getting YouTube search topics: {e}")
        
        logger.info(f"Found {len(topics)} search topics from YouTube")
        return topics
    
    def _get_google_trends_topics(self) -> List[Topic]:
        """Get trending topics from Google Trends."""
        logger.info("Analyzing Google Trends")
        
        topics = []
        try:
            # This would integrate with pytrends library
            # For now, we'll simulate some trending topics
            trending_keywords = [
                f"{self.niche} 2024",
                f"{self.niche} trends",
                f"{self.niche} techniques",
                f"{self.niche} strategies",
                f"{self.niche} methods"
            ]
            
            for keyword in trending_keywords:
                topic = Topic(
                    title=f"Latest {keyword.title()}",
                    description=f"Trending topic: {keyword}",
                    keywords=[keyword],
                    category=self._categorize_topic(keyword),
                    difficulty="easy",
                    potential_views=10000,
                    competition_level="medium",
                    trending_score=0.6 * self.source_weights["google_trends"],
                    source="google_trends",
                    created_at=datetime.now(),
                    metadata={
                        "trending_keyword": keyword,
                        "search_volume": "high"
                    }
                )
                topics.append(topic)
                
        except Exception as e:
            logger.error(f"Error getting Google Trends topics: {e}")
        
        logger.info(f"Found {len(topics)} trending topics from Google Trends")
        return topics
    
    def _get_social_media_topics(self) -> List[Topic]:
        """Get trending topics from social media platforms."""
        logger.info("Analyzing social media trends")
        
        topics = []
        try:
            # This would integrate with Twitter API, Reddit API, etc.
            # For now, we'll simulate some social media topics
            social_topics = [
                f"{self.niche} hacks",
                f"{self.niche} secrets",
                f"{self.niche} motivation",
                f"{self.niche} inspiration",
                f"{self.niche} success stories"
            ]
            
            for topic_title in social_topics:
                topic = Topic(
                    title=topic_title.title(),
                    description=f"Social media trending: {topic_title}",
                    keywords=[topic_title],
                    category=self._categorize_topic(topic_title),
                    difficulty="easy",
                    potential_views=5000,
                    competition_level="low",
                    trending_score=0.4 * self.source_weights["social_media"],
                    source="social_media",
                    created_at=datetime.now(),
                    metadata={
                        "social_platform": "twitter",
                        "engagement": "high"
                    }
                )
                topics.append(topic)
                
        except Exception as e:
            logger.error(f"Error getting social media topics: {e}")
        
        logger.info(f"Found {len(topics)} trending topics from social media")
        return topics
    
    def _extract_keywords(self, text: str) -> List[str]:
        """Extract keywords from text."""
        # Simple keyword extraction - in production, use NLP libraries
        words = text.lower().split()
        
        # Filter out common words
        stop_words = {
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
            'of', 'with', 'by', 'is', 'are', 'was', 'were', 'be', 'been', 'have',
            'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should',
            'may', 'might', 'can', 'this', 'that', 'these', 'those', 'i', 'you',
            'he', 'she', 'it', 'we', 'they', 'me', 'him', 'her', 'us', 'them'
        }
        
        keywords = [word for word in words if word not in stop_words and len(word) > 2]
        
        # Remove duplicates and return top keywords
        unique_keywords = list(set(keywords))
        return unique_keywords[:10]
    
    def _calculate_trending_score(self, video: Dict[str, Any]) -> float:
        """Calculate trending score for a video."""
        try:
            views = video.get('view_count', 0)
            likes = video.get('like_count', 0)
            
            # Calculate engagement rate
            engagement_rate = likes / max(views, 1) if views > 0 else 0
            
            # Calculate recency score (newer videos get higher scores)
            published_at = datetime.fromisoformat(video['published_at'].replace('Z', '+00:00'))
            hours_ago = (datetime.now(published_at.tzinfo) - published_at).total_seconds() / 3600
            recency_score = max(0, 1 - (hours_ago / 168))  # Decay over a week
            
            # Combine factors
            trending_score = (engagement_rate * 0.4 + recency_score * 0.6)
            
            return min(trending_score, 1.0)
            
        except Exception as e:
            logger.error(f"Error calculating trending score: {e}")
            return 0.5
    
    def _generate_topic_title(self, original_title: str) -> str:
        """Generate a new topic title based on original."""
        # Simple title generation - in production, use AI
        variations = [
            f"How to {original_title.lower()}",
            f"5 {original_title} Tips",
            f"The Ultimate Guide to {original_title}",
            f"{original_title} Explained",
            f"Master {original_title} in 2024"
        ]
        
        # Return a variation that fits our niche
        for variation in variations:
            if self.niche.lower() in variation.lower():
                return variation
        
        return variations[0]
    
    def _categorize_topic(self, title: str) -> str:
        """Categorize a topic based on its title."""
        title_lower = title.lower()
        
        if any(word in title_lower for word in ['how', 'guide', 'tutorial', 'learn']):
            return 'educational'
        elif any(word in title_lower for word in ['tips', 'hacks', 'secrets']):
            return 'tips'
        elif any(word in title_lower for word in ['review', 'comparison', 'vs']):
            return 'review'
        elif any(word in title_lower for word in ['motivation', 'inspiration', 'success']):
            return 'motivational'
        else:
            return 'general'
    
    def _assess_competition(self, video: Dict[str, Any]) -> str:
        """Assess competition level for a topic."""
        views = video.get('view_count', 0)
        likes = video.get('like_count', 0)
        
        # Simple competition assessment
        if views > 1000000:
            return 'high'
        elif views > 100000:
            return 'medium'
        else:
            return 'low'
    
    def _score_topics(self, topics: List[Topic]) -> List[Topic]:
        """Score and rank topics based on multiple factors."""
        for topic in topics:
            # Calculate final trending score
            base_score = topic.trending_score
            
            # Adjust based on competition (lower competition = higher score)
            competition_multiplier = {
                'low': 1.2,
                'medium': 1.0,
                'high': 0.8
            }
            
            # Adjust based on difficulty (easier = higher score)
            difficulty_multiplier = {
                'easy': 1.1,
                'medium': 1.0,
                'hard': 0.9
            }
            
            final_score = (base_score * 
                          competition_multiplier.get(topic.competition_level, 1.0) *
                          difficulty_multiplier.get(topic.difficulty, 1.0))
            
            topic.trending_score = final_score
        
        return topics
    
    def _filter_topics(self, topics: List[Topic]) -> List[Topic]:
        """Filter and deduplicate topics."""
        # Remove duplicates based on title similarity
        unique_topics = []
        seen_titles = set()
        
        for topic in topics:
            title_key = topic.title.lower().strip()
            if title_key not in seen_titles:
                seen_titles.add(title_key)
                unique_topics.append(topic)
        
        # Filter by minimum trending score
        filtered_topics = [topic for topic in unique_topics if topic.trending_score > 0.3]
        
        return filtered_topics
    
    def save_topics(self, topics: List[Topic], filename: Optional[str] = None) -> str:
        """Save topics to a JSON file.
        
        Args:
            topics: List of topics to save
            filename: Optional filename (defaults to timestamp)
            
        Returns:
            Path to saved file
        """
        if not filename:
            timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
            filename = f"data/topics/topics_{timestamp}.json"
        
        # Convert topics to dictionaries
        topics_data = []
        for topic in topics:
            topic_dict = {
                'title': topic.title,
                'description': topic.description,
                'keywords': topic.keywords,
                'category': topic.category,
                'difficulty': topic.difficulty,
                'potential_views': topic.potential_views,
                'competition_level': topic.competition_level,
                'trending_score': topic.trending_score,
                'source': topic.source,
                'created_at': topic.created_at.isoformat(),
                'metadata': topic.metadata
            }
            topics_data.append(topic_dict)
        
        # Save to file
        with open(filename, 'w') as f:
            json.dump(topics_data, f, indent=2)
        
        logger.info(f"Saved {len(topics)} topics to {filename}")
        return filename
    
    def load_topics(self, filename: str) -> List[Topic]:
        """Load topics from a JSON file.
        
        Args:
            filename: Path to topics file
            
        Returns:
            List of loaded topics
        """
        try:
            with open(filename, 'r') as f:
                topics_data = json.load(f)
            
            topics = []
            for topic_dict in topics_data:
                topic = Topic(
                    title=topic_dict['title'],
                    description=topic_dict['description'],
                    keywords=topic_dict['keywords'],
                    category=topic_dict['category'],
                    difficulty=topic_dict['difficulty'],
                    potential_views=topic_dict['potential_views'],
                    competition_level=topic_dict['competition_level'],
                    trending_score=topic_dict['trending_score'],
                    source=topic_dict['source'],
                    created_at=datetime.fromisoformat(topic_dict['created_at']),
                    metadata=topic_dict['metadata']
                )
                topics.append(topic)
            
            logger.info(f"Loaded {len(topics)} topics from {filename}")
            return topics
            
        except Exception as e:
            logger.error(f"Error loading topics: {e}")
            return []
    
    def get_top_topics(self, count: int = 5) -> List[Topic]:
        """Get the top trending topics.
        
        Args:
            count: Number of top topics to return
            
        Returns:
            List of top topics
        """
        # Discover new topics
        all_topics = self.discover_trending_topics(max_topics=50)
        
        # Sort by trending score and return top topics
        sorted_topics = sorted(all_topics, key=lambda x: x.trending_score, reverse=True)
        
        return sorted_topics[:count]
