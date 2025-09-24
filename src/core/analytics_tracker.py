"""
Analytics Tracker Module
Handles YouTube analytics data collection, analysis, and optimization insights.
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


class AnalyticsTracker:
    """Handles YouTube analytics tracking and optimization."""
    
    def __init__(self):
        """Initialize analytics tracker."""
        self.youtube_api = YouTubeAPI()
        self.content_config = config.get_content_config()
        self.branding_config = config.get_branding_config()
        
        # Create analytics directory
        self.analytics_dir = Path("data/analytics")
        self.analytics_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info("Analytics tracker initialized")
    
    def collect_video_analytics(self, video_id: str, days: int = 30) -> Dict[str, Any]:
        """Collect analytics data for a specific video.
        
        Args:
            video_id: YouTube video ID
            days: Number of days to collect data for
            
        Returns:
            Analytics data dictionary
        """
        try:
            if not self.youtube_api.is_authenticated():
                logger.error("YouTube API not authenticated")
                return {"error": "YouTube API not authenticated"}
            
            logger.info(f"Collecting analytics for video: {video_id}")
            
            # Get video details
            video_details = self._get_video_details(video_id)
            if not video_details:
                return {"error": "Could not retrieve video details"}
            
            # Get analytics data (this would require YouTube Analytics API)
            analytics_data = self._get_analytics_data(video_id, days)
            
            # Combine data
            combined_data = {
                "video_id": video_id,
                "video_details": video_details,
                "analytics": analytics_data,
                "collected_at": datetime.now().isoformat(),
                "period_days": days
            }
            
            # Save analytics data
            self._save_analytics_data(video_id, combined_data)
            
            logger.info(f"Analytics collected for video {video_id}")
            return combined_data
            
        except Exception as e:
            logger.error(f"Error collecting video analytics: {e}")
            return {"error": str(e)}
    
    def _get_video_details(self, video_id: str) -> Optional[Dict[str, Any]]:
        """Get basic video details from YouTube Data API."""
        try:
            # This would use the YouTube Data API to get video details
            # For now, we'll return a placeholder structure
            
            video_details = {
                "video_id": video_id,
                "title": "Video Title",
                "description": "Video Description",
                "published_at": datetime.now().isoformat(),
                "duration": "PT10M30S",
                "view_count": 0,
                "like_count": 0,
                "comment_count": 0,
                "category_id": "22",
                "tags": [],
                "thumbnail_url": ""
            }
            
            return video_details
            
        except Exception as e:
            logger.error(f"Error getting video details: {e}")
            return None
    
    def _get_analytics_data(self, video_id: str, days: int) -> Dict[str, Any]:
        """Get analytics data from YouTube Analytics API."""
        try:
            # This would use the YouTube Analytics API
            # For now, we'll return placeholder data
            
            analytics_data = {
                "views": {
                    "total": 0,
                    "daily": [],
                    "growth_rate": 0.0
                },
                "watch_time": {
                    "total_minutes": 0,
                    "average_duration": 0,
                    "retention_rate": 0.0
                },
                "engagement": {
                    "likes": 0,
                    "dislikes": 0,
                    "comments": 0,
                    "shares": 0,
                    "subscribers_gained": 0
                },
                "demographics": {
                    "age_groups": {},
                    "genders": {},
                    "countries": {},
                    "languages": {}
                },
                "traffic_sources": {
                    "youtube_search": 0,
                    "suggested_videos": 0,
                    "external": 0,
                    "direct": 0
                },
                "revenue": {
                    "estimated_revenue": 0.0,
                    "cpm": 0.0,
                    "rpm": 0.0
                }
            }
            
            return analytics_data
            
        except Exception as e:
            logger.error(f"Error getting analytics data: {e}")
            return {}
    
    def _save_analytics_data(self, video_id: str, data: Dict[str, Any]) -> None:
        """Save analytics data to file."""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"analytics_{video_id}_{timestamp}.json"
            filepath = self.analytics_dir / filename
            
            with open(filepath, 'w') as f:
                json.dump(data, f, indent=2)
            
            logger.info(f"Analytics data saved: {filepath}")
            
        except Exception as e:
            logger.error(f"Error saving analytics data: {e}")
    
    def analyze_performance(self, video_ids: List[str]) -> Dict[str, Any]:
        """Analyze performance across multiple videos.
        
        Args:
            video_ids: List of video IDs to analyze
            
        Returns:
            Performance analysis results
        """
        try:
            logger.info(f"Analyzing performance for {len(video_ids)} videos")
            
            all_analytics = []
            
            # Collect analytics for each video
            for video_id in video_ids:
                analytics = self.collect_video_analytics(video_id)
                if "error" not in analytics:
                    all_analytics.append(analytics)
            
            if not all_analytics:
                return {"error": "No analytics data available"}
            
            # Perform analysis
            analysis = {
                "total_videos": len(all_analytics),
                "analysis_date": datetime.now().isoformat(),
                "performance_metrics": self._calculate_performance_metrics(all_analytics),
                "top_performers": self._identify_top_performers(all_analytics),
                "content_insights": self._analyze_content_patterns(all_analytics),
                "optimization_recommendations": self._generate_recommendations(all_analytics)
            }
            
            # Save analysis
            self._save_performance_analysis(analysis)
            
            logger.info("Performance analysis completed")
            return analysis
            
        except Exception as e:
            logger.error(f"Error analyzing performance: {e}")
            return {"error": str(e)}
    
    def _calculate_performance_metrics(self, analytics_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculate overall performance metrics."""
        try:
            total_views = sum(data["analytics"]["views"]["total"] for data in analytics_data)
            total_watch_time = sum(data["analytics"]["watch_time"]["total_minutes"] for data in analytics_data)
            total_likes = sum(data["analytics"]["engagement"]["likes"] for data in analytics_data)
            total_comments = sum(data["analytics"]["engagement"]["comments"] for data in analytics_data)
            
            metrics = {
                "total_views": total_views,
                "total_watch_time_minutes": total_watch_time,
                "total_likes": total_likes,
                "total_comments": total_comments,
                "average_views_per_video": total_views / len(analytics_data) if analytics_data else 0,
                "average_watch_time_per_video": total_watch_time / len(analytics_data) if analytics_data else 0,
                "engagement_rate": (total_likes + total_comments) / total_views if total_views > 0 else 0,
                "average_retention_rate": sum(data["analytics"]["watch_time"]["retention_rate"] for data in analytics_data) / len(analytics_data) if analytics_data else 0
            }
            
            return metrics
            
        except Exception as e:
            logger.error(f"Error calculating performance metrics: {e}")
            return {}
    
    def _identify_top_performers(self, analytics_data: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
        """Identify top performing videos in different categories."""
        try:
            # Sort by different metrics
            by_views = sorted(analytics_data, key=lambda x: x["analytics"]["views"]["total"], reverse=True)
            by_engagement = sorted(analytics_data, key=lambda x: x["analytics"]["engagement"]["likes"] + x["analytics"]["engagement"]["comments"], reverse=True)
            by_retention = sorted(analytics_data, key=lambda x: x["analytics"]["watch_time"]["retention_rate"], reverse=True)
            
            top_performers = {
                "by_views": by_views[:5],
                "by_engagement": by_engagement[:5],
                "by_retention": by_retention[:5]
            }
            
            return top_performers
            
        except Exception as e:
            logger.error(f"Error identifying top performers: {e}")
            return {}
    
    def _analyze_content_patterns(self, analytics_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze content patterns and trends."""
        try:
            # Analyze title patterns
            titles = [data["video_details"]["title"] for data in analytics_data]
            title_insights = self._analyze_title_patterns(titles, analytics_data)
            
            # Analyze duration patterns
            durations = [data["video_details"]["duration"] for data in analytics_data]
            duration_insights = self._analyze_duration_patterns(durations, analytics_data)
            
            # Analyze tag patterns
            all_tags = []
            for data in analytics_data:
                all_tags.extend(data["video_details"].get("tags", []))
            tag_insights = self._analyze_tag_patterns(all_tags, analytics_data)
            
            content_insights = {
                "title_analysis": title_insights,
                "duration_analysis": duration_insights,
                "tag_analysis": tag_insights,
                "publishing_patterns": self._analyze_publishing_patterns(analytics_data)
            }
            
            return content_insights
            
        except Exception as e:
            logger.error(f"Error analyzing content patterns: {e}")
            return {}
    
    def _analyze_title_patterns(self, titles: List[str], analytics_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze title patterns and their impact on performance."""
        try:
            # Simple analysis - in production, use more sophisticated NLP
            title_lengths = [len(title) for title in titles]
            
            # Correlate title length with performance
            title_performance = []
            for i, data in enumerate(analytics_data):
                title_performance.append({
                    "length": title_lengths[i],
                    "views": data["analytics"]["views"]["total"],
                    "engagement": data["analytics"]["engagement"]["likes"] + data["analytics"]["engagement"]["comments"]
                })
            
            # Find optimal title length
            optimal_length = 0
            best_performance = 0
            
            for length in range(min(title_lengths), max(title_lengths) + 1):
                length_videos = [tp for tp in title_performance if tp["length"] == length]
                if length_videos:
                    avg_performance = sum(tp["views"] for tp in length_videos) / len(length_videos)
                    if avg_performance > best_performance:
                        best_performance = avg_performance
                        optimal_length = length
            
            return {
                "average_length": sum(title_lengths) / len(title_lengths),
                "optimal_length": optimal_length,
                "length_distribution": {
                    "short": len([t for t in title_lengths if t < 40]),
                    "medium": len([t for t in title_lengths if 40 <= t <= 60]),
                    "long": len([t for t in title_lengths if t > 60])
                }
            }
            
        except Exception as e:
            logger.error(f"Error analyzing title patterns: {e}")
            return {}
    
    def _analyze_duration_patterns(self, durations: List[str], analytics_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze video duration patterns and their impact on performance."""
        try:
            # Convert ISO 8601 durations to seconds
            duration_seconds = []
            for duration in durations:
                # Simple parsing - in production, use proper ISO 8601 parser
                if duration.startswith("PT"):
                    duration_str = duration[2:]
                    minutes = 0
                    seconds = 0
                    
                    if "M" in duration_str:
                        minutes = int(duration_str.split("M")[0])
                    if "S" in duration_str:
                        seconds = int(duration_str.split("S")[0].split("M")[-1])
                    
                    total_seconds = minutes * 60 + seconds
                    duration_seconds.append(total_seconds)
                else:
                    duration_seconds.append(0)
            
            # Analyze duration vs performance
            duration_performance = []
            for i, data in enumerate(analytics_data):
                duration_performance.append({
                    "duration_seconds": duration_seconds[i],
                    "views": data["analytics"]["views"]["total"],
                    "retention": data["analytics"]["watch_time"]["retention_rate"]
                })
            
            # Find optimal duration
            optimal_duration = 0
            best_performance = 0
            
            for duration in range(min(duration_seconds), max(duration_seconds) + 1, 60):  # 1-minute intervals
                duration_videos = [dp for dp in duration_performance if abs(dp["duration_seconds"] - duration) < 60]
                if duration_videos:
                    avg_performance = sum(dp["views"] for dp in duration_videos) / len(duration_videos)
                    if avg_performance > best_performance:
                        best_performance = avg_performance
                        optimal_duration = duration
            
            return {
                "average_duration_seconds": sum(duration_seconds) / len(duration_seconds),
                "optimal_duration_seconds": optimal_duration,
                "duration_distribution": {
                    "short": len([d for d in duration_seconds if d < 300]),  # < 5 min
                    "medium": len([d for d in duration_seconds if 300 <= d <= 900]),  # 5-15 min
                    "long": len([d for d in duration_seconds if d > 900])  # > 15 min
                }
            }
            
        except Exception as e:
            logger.error(f"Error analyzing duration patterns: {e}")
            return {}
    
    def _analyze_tag_patterns(self, tags: List[str], analytics_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze tag usage patterns and their impact on performance."""
        try:
            # Count tag frequency
            tag_counts = {}
            for tag in tags:
                tag_counts[tag] = tag_counts.get(tag, 0) + 1
            
            # Find most common tags
            most_common_tags = sorted(tag_counts.items(), key=lambda x: x[1], reverse=True)[:10]
            
            # Analyze tag performance (simplified)
            tag_performance = {}
            for data in analytics_data:
                video_tags = data["video_details"].get("tags", [])
                video_views = data["analytics"]["views"]["total"]
                
                for tag in video_tags:
                    if tag not in tag_performance:
                        tag_performance[tag] = {"total_views": 0, "video_count": 0}
                    tag_performance[tag]["total_views"] += video_views
                    tag_performance[tag]["video_count"] += 1
            
            # Calculate average performance per tag
            for tag in tag_performance:
                tag_performance[tag]["average_views"] = tag_performance[tag]["total_views"] / tag_performance[tag]["video_count"]
            
            # Find best performing tags
            best_tags = sorted(tag_performance.items(), key=lambda x: x[1]["average_views"], reverse=True)[:10]
            
            return {
                "most_common_tags": most_common_tags,
                "best_performing_tags": best_tags,
                "total_unique_tags": len(tag_counts)
            }
            
        except Exception as e:
            logger.error(f"Error analyzing tag patterns: {e}")
            return {}
    
    def _analyze_publishing_patterns(self, analytics_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze publishing time patterns and their impact on performance."""
        try:
            # Extract publishing times
            publishing_times = []
            for data in analytics_data:
                published_at = data["video_details"]["published_at"]
                if published_at:
                    try:
                        pub_time = datetime.fromisoformat(published_at.replace('Z', '+00:00'))
                        publishing_times.append({
                            "hour": pub_time.hour,
                            "day_of_week": pub_time.weekday(),
                            "views": data["analytics"]["views"]["total"]
                        })
                    except:
                        continue
            
            if not publishing_times:
                return {}
            
            # Analyze by hour
            hourly_performance = {}
            for pt in publishing_times:
                hour = pt["hour"]
                if hour not in hourly_performance:
                    hourly_performance[hour] = {"total_views": 0, "video_count": 0}
                hourly_performance[hour]["total_views"] += pt["views"]
                hourly_performance[hour]["video_count"] += 1
            
            # Calculate average performance per hour
            for hour in hourly_performance:
                hourly_performance[hour]["average_views"] = hourly_performance[hour]["total_views"] / hourly_performance[hour]["video_count"]
            
            # Find best publishing hours
            best_hours = sorted(hourly_performance.items(), key=lambda x: x[1]["average_views"], reverse=True)[:5]
            
            return {
                "best_publishing_hours": best_hours,
                "hourly_distribution": hourly_performance
            }
            
        except Exception as e:
            logger.error(f"Error analyzing publishing patterns: {e}")
            return {}
    
    def _generate_recommendations(self, analytics_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Generate optimization recommendations based on analytics."""
        try:
            recommendations = []
            
            # Analyze performance metrics
            total_views = sum(data["analytics"]["views"]["total"] for data in analytics_data)
            total_videos = len(analytics_data)
            avg_views = total_views / total_videos if total_videos > 0 else 0
            
            # Generate recommendations based on patterns
            if avg_views < 1000:
                recommendations.append({
                    "type": "content_quality",
                    "priority": "high",
                    "title": "Improve Content Quality",
                    "description": "Average views are below 1000. Focus on creating more engaging and valuable content.",
                    "action": "Review top-performing videos and identify what makes them successful"
                })
            
            # Check engagement rate
            total_engagement = sum(data["analytics"]["engagement"]["likes"] + data["analytics"]["engagement"]["comments"] for data in analytics_data)
            engagement_rate = total_engagement / total_views if total_views > 0 else 0
            
            if engagement_rate < 0.05:  # Less than 5%
                recommendations.append({
                    "type": "engagement",
                    "priority": "medium",
                    "title": "Increase Audience Engagement",
                    "description": "Low engagement rate detected. Focus on creating more interactive content.",
                    "action": "Add calls-to-action, ask questions, and encourage comments"
                })
            
            # Check retention rate
            avg_retention = sum(data["analytics"]["watch_time"]["retention_rate"] for data in analytics_data) / total_videos if total_videos > 0 else 0
            
            if avg_retention < 0.3:  # Less than 30%
                recommendations.append({
                    "type": "retention",
                    "priority": "high",
                    "title": "Improve Video Retention",
                    "description": "Low retention rate detected. Focus on keeping viewers engaged throughout the video.",
                    "action": "Improve hook, add visual elements, and maintain pacing"
                })
            
            return recommendations
            
        except Exception as e:
            logger.error(f"Error generating recommendations: {e}")
            return []
    
    def _save_performance_analysis(self, analysis: Dict[str, Any]) -> None:
        """Save performance analysis to file."""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"performance_analysis_{timestamp}.json"
            filepath = self.analytics_dir / filename
            
            with open(filepath, 'w') as f:
                json.dump(analysis, f, indent=2)
            
            logger.info(f"Performance analysis saved: {filepath}")
            
        except Exception as e:
            logger.error(f"Error saving performance analysis: {e}")
    
    def get_analytics_summary(self, days: int = 30) -> Dict[str, Any]:
        """Get a summary of analytics data for the specified period."""
        try:
            # Get all analytics files from the specified period
            cutoff_time = time.time() - (days * 24 * 60 * 60)
            analytics_files = []
            
            for file in self.analytics_dir.glob("analytics_*.json"):
                if file.stat().st_mtime > cutoff_time:
                    analytics_files.append(file)
            
            if not analytics_files:
                return {"error": "No analytics data available for the specified period"}
            
            # Load and aggregate data
            all_data = []
            for file in analytics_files:
                try:
                    with open(file, 'r') as f:
                        data = json.load(f)
                    all_data.append(data)
                except Exception as e:
                    logger.error(f"Error loading analytics file {file}: {e}")
            
            # Create summary
            summary = {
                "period_days": days,
                "total_videos_analyzed": len(all_data),
                "summary_date": datetime.now().isoformat(),
                "aggregate_metrics": self._calculate_performance_metrics(all_data),
                "recent_analytics_files": len(analytics_files)
            }
            
            return summary
            
        except Exception as e:
            logger.error(f"Error getting analytics summary: {e}")
            return {"error": str(e)}
    
    def is_available(self) -> bool:
        """Check if analytics tracking is available.
        
        Returns:
            True if available, False otherwise
        """
        return self.youtube_api.is_authenticated()
