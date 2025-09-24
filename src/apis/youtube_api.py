"""
YouTube Data API Integration
Handles topic research, trend analysis, and video upload functionality.
"""

import os
import json
import time
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from loguru import logger

from ..core.config_manager import config


class YouTubeAPI:
    """YouTube Data API client for automation pipeline."""
    
    # YouTube API scopes
    SCOPES = [
        'https://www.googleapis.com/auth/youtube.readonly',
        'https://www.googleapis.com/auth/youtube.upload',
        'https://www.googleapis.com/auth/youtube.force-ssl'
    ]
    
    def __init__(self):
        """Initialize YouTube API client."""
        self.youtube_config = config.get_youtube_config()
        self.service = None
        self.credentials = None
        self._authenticate()
    
    def _authenticate(self) -> None:
        """Authenticate with YouTube API."""
        try:
            # Try to load existing credentials
            creds_file = 'config/youtube_credentials.json'
            token_file = 'config/youtube_token.json'
            
            if os.path.exists(token_file):
                self.credentials = Credentials.from_authorized_user_file(token_file, self.SCOPES)
            
            # If there are no valid credentials, get new ones
            if not self.credentials or not self.credentials.valid:
                if self.credentials and self.credentials.expired and self.credentials.refresh_token:
                    self.credentials.refresh(Request())
                else:
                    if os.path.exists(creds_file):
                        flow = InstalledAppFlow.from_client_secrets_file(creds_file, self.SCOPES)
                        self.credentials = flow.run_local_server(port=0)
                    else:
                        logger.error("YouTube credentials file not found. Please set up OAuth2 credentials.")
                        return
                
                # Save credentials for next run
                with open(token_file, 'w') as token:
                    token.write(self.credentials.to_json())
            
            # Build the YouTube service
            self.service = build('youtube', 'v3', credentials=self.credentials)
            logger.info("YouTube API authentication successful")
            
        except Exception as e:
            logger.error(f"YouTube API authentication failed: {e}")
            self.service = None
    
    def get_trending_videos(self, 
                          category_id: str = "0", 
                          region_code: str = "US", 
                          max_results: int = 50) -> List[Dict[str, Any]]:
        """Get trending videos from YouTube.
        
        Args:
            category_id: Video category ID (0 = All categories)
            region_code: Region code (e.g., 'US', 'GB', 'CA')
            max_results: Maximum number of results to return
            
        Returns:
            List of trending video data
        """
        if not self.service:
            logger.error("YouTube service not initialized")
            return []
        
        try:
            request = self.service.videos().list(
                part="snippet,statistics,contentDetails",
                chart="mostPopular",
                regionCode=region_code,
                categoryId=category_id,
                maxResults=max_results
            )
            
            response = request.execute()
            videos = []
            
            for item in response.get('items', []):
                video_data = {
                    'video_id': item['id'],
                    'title': item['snippet']['title'],
                    'description': item['snippet']['description'],
                    'channel_title': item['snippet']['channelTitle'],
                    'published_at': item['snippet']['publishedAt'],
                    'view_count': int(item['statistics'].get('viewCount', 0)),
                    'like_count': int(item['statistics'].get('likeCount', 0)),
                    'comment_count': int(item['statistics'].get('commentCount', 0)),
                    'duration': item['contentDetails']['duration'],
                    'tags': item['snippet'].get('tags', []),
                    'category_id': item['snippet']['categoryId'],
                    'thumbnail_url': item['snippet']['thumbnails']['high']['url']
                }
                videos.append(video_data)
            
            logger.info(f"Retrieved {len(videos)} trending videos")
            return videos
            
        except HttpError as e:
            logger.error(f"YouTube API error: {e}")
            return []
        except Exception as e:
            logger.error(f"Error getting trending videos: {e}")
            return []
    
    def search_videos(self, 
                     query: str, 
                     max_results: int = 25,
                     order: str = "relevance",
                     published_after: Optional[datetime] = None) -> List[Dict[str, Any]]:
        """Search for videos on YouTube.
        
        Args:
            query: Search query
            max_results: Maximum number of results
            order: Sort order (relevance, date, rating, viewCount, title)
            published_after: Only return videos published after this date
            
        Returns:
            List of search results
        """
        if not self.service:
            logger.error("YouTube service not initialized")
            return []
        
        try:
            search_params = {
                'part': 'snippet',
                'q': query,
                'type': 'video',
                'maxResults': max_results,
                'order': order
            }
            
            if published_after:
                search_params['publishedAfter'] = published_after.isoformat() + 'Z'
            
            request = self.service.search().list(**search_params)
            response = request.execute()
            
            videos = []
            for item in response.get('items', []):
                video_data = {
                    'video_id': item['id']['videoId'],
                    'title': item['snippet']['title'],
                    'description': item['snippet']['description'],
                    'channel_title': item['snippet']['channelTitle'],
                    'published_at': item['snippet']['publishedAt'],
                    'thumbnail_url': item['snippet']['thumbnails']['high']['url']
                }
                videos.append(video_data)
            
            logger.info(f"Found {len(videos)} videos for query: {query}")
            return videos
            
        except HttpError as e:
            logger.error(f"YouTube API error: {e}")
            return []
        except Exception as e:
            logger.error(f"Error searching videos: {e}")
            return []
    
    def get_video_details(self, video_ids: List[str]) -> List[Dict[str, Any]]:
        """Get detailed information for specific videos.
        
        Args:
            video_ids: List of video IDs
            
        Returns:
            List of video details
        """
        if not self.service:
            logger.error("YouTube service not initialized")
            return []
        
        try:
            request = self.service.videos().list(
                part="snippet,statistics,contentDetails",
                id=','.join(video_ids)
            )
            
            response = request.execute()
            videos = []
            
            for item in response.get('items', []):
                video_data = {
                    'video_id': item['id'],
                    'title': item['snippet']['title'],
                    'description': item['snippet']['description'],
                    'channel_title': item['snippet']['channelTitle'],
                    'published_at': item['snippet']['publishedAt'],
                    'view_count': int(item['statistics'].get('viewCount', 0)),
                    'like_count': int(item['statistics'].get('likeCount', 0)),
                    'comment_count': int(item['statistics'].get('commentCount', 0)),
                    'duration': item['contentDetails']['duration'],
                    'tags': item['snippet'].get('tags', []),
                    'category_id': item['snippet']['categoryId']
                }
                videos.append(video_data)
            
            logger.info(f"Retrieved details for {len(videos)} videos")
            return videos
            
        except HttpError as e:
            logger.error(f"YouTube API error: {e}")
            return []
        except Exception as e:
            logger.error(f"Error getting video details: {e}")
            return []
    
    def get_channel_videos(self, 
                          channel_id: str, 
                          max_results: int = 50) -> List[Dict[str, Any]]:
        """Get videos from a specific channel.
        
        Args:
            channel_id: YouTube channel ID
            max_results: Maximum number of results
            
        Returns:
            List of channel videos
        """
        if not self.service:
            logger.error("YouTube service not initialized")
            return []
        
        try:
            # First, get the uploads playlist ID
            channel_request = self.service.channels().list(
                part="contentDetails",
                id=channel_id
            )
            channel_response = channel_request.execute()
            
            if not channel_response.get('items'):
                logger.error(f"Channel {channel_id} not found")
                return []
            
            uploads_playlist_id = channel_response['items'][0]['contentDetails']['relatedPlaylists']['uploads']
            
            # Get videos from the uploads playlist
            playlist_request = self.service.playlistItems().list(
                part="snippet",
                playlistId=uploads_playlist_id,
                maxResults=max_results
            )
            playlist_response = playlist_request.execute()
            
            videos = []
            for item in playlist_response.get('items', []):
                video_data = {
                    'video_id': item['snippet']['resourceId']['videoId'],
                    'title': item['snippet']['title'],
                    'description': item['snippet']['description'],
                    'published_at': item['snippet']['publishedAt'],
                    'thumbnail_url': item['snippet']['thumbnails']['high']['url']
                }
                videos.append(video_data)
            
            logger.info(f"Retrieved {len(videos)} videos from channel {channel_id}")
            return videos
            
        except HttpError as e:
            logger.error(f"YouTube API error: {e}")
            return []
        except Exception as e:
            logger.error(f"Error getting channel videos: {e}")
            return []
    
    def upload_video(self, 
                    video_file: str,
                    title: str,
                    description: str,
                    tags: List[str],
                    category_id: str = "22",
                    privacy_status: str = "private",
                    publish_at: Optional[datetime] = None) -> Optional[str]:
        """Upload a video to YouTube.
        
        Args:
            video_file: Path to video file
            title: Video title
            description: Video description
            tags: List of tags
            category_id: YouTube category ID
            privacy_status: Privacy status (private, public, unlisted)
            publish_at: Scheduled publish time (optional)
            
        Returns:
            Video ID if successful, None otherwise
        """
        if not self.service:
            logger.error("YouTube service not initialized")
            return None
        
        try:
            # Prepare video metadata
            body = {
                'snippet': {
                    'title': title,
                    'description': description,
                    'tags': tags,
                    'categoryId': category_id
                },
                'status': {
                    'privacyStatus': privacy_status
                }
            }
            
            # Add scheduled publish time if provided
            if publish_at:
                body['status']['publishAt'] = publish_at.isoformat() + 'Z'
            
            # Upload the video
            with open(video_file, 'rb') as video_data:
                upload_request = self.service.videos().insert(
                    part=','.join(body.keys()),
                    body=body,
                    media_body=video_data
                )
                
                response = upload_request.execute()
                video_id = response['id']
                
                logger.info(f"Video uploaded successfully: {video_id}")
                return video_id
                
        except HttpError as e:
            logger.error(f"YouTube API error during upload: {e}")
            return None
        except Exception as e:
            logger.error(f"Error uploading video: {e}")
            return None
    
    def set_thumbnail(self, video_id: str, thumbnail_file: str) -> bool:
        """Set a custom thumbnail for a video.
        
        Args:
            video_id: YouTube video ID
            thumbnail_file: Path to thumbnail image file
            
        Returns:
            True if successful, False otherwise
        """
        if not self.service:
            logger.error("YouTube service not initialized")
            return False
        
        try:
            with open(thumbnail_file, 'rb') as thumbnail_data:
                self.service.thumbnails().set(
                    videoId=video_id,
                    media_body=thumbnail_data
                ).execute()
            
            logger.info(f"Thumbnail set for video {video_id}")
            return True
            
        except HttpError as e:
            logger.error(f"YouTube API error setting thumbnail: {e}")
            return False
        except Exception as e:
            logger.error(f"Error setting thumbnail: {e}")
            return False
    
    def get_quota_usage(self) -> Dict[str, Any]:
        """Get current API quota usage information.
        
        Returns:
            Dictionary with quota information
        """
        # Note: YouTube API doesn't provide real-time quota information
        # This is a placeholder for tracking our own usage
        return {
            "quota_limit": self.youtube_config.get("quota_limit", 10000),
            "estimated_usage": 0,  # Would need to track this manually
            "remaining_quota": 10000
        }
    
    def is_authenticated(self) -> bool:
        """Check if the API client is properly authenticated.
        
        Returns:
            True if authenticated, False otherwise
        """
        return self.service is not None and self.credentials is not None
