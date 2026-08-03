from typing import Dict, Optional, List, Any
import asyncio
import yt_dlp
from utils.logger import get_logger
from utils.validators import sanitize_filename

logger = get_logger(__name__)


class MetadataExtractor:
    """
    Extracts metadata from video URLs using yt-dlp
    """
    
    def __init__(self):
        self.ydl_opts = {
            'quiet': True,
            'no_warnings': True,
            'extract_flat': False,
            'skip_download': True,
        }
    
    async def extract_metadata(self, url: str) -> Optional[Dict[str, Any]]:
        """
        Extract video metadata from URL
        
        Args:
            url: Video URL
            
        Returns:
            Dictionary containing video metadata or None if failed
        """
        try:
            logger.info(f"Extracting metadata from: {url}")
            
            # Run yt-dlp in thread pool to avoid blocking
            info = await asyncio.to_thread(self._extract_info, url)
            
            if not info:
                return None
            
            # Parse and structure the metadata
            metadata = self._parse_metadata(info)
            logger.info(f"Successfully extracted metadata: {metadata.get('title', 'Unknown')}")
            
            return metadata
            
        except Exception as e:
            logger.error(f"Failed to extract metadata: {e}")
            return None
    
    def _extract_info(self, url: str) -> Optional[Dict]:
        """
        Extract info using yt-dlp (blocking operation)
        
        Args:
            url: Video URL
            
        Returns:
            Video information dictionary
        """
        try:
            with yt_dlp.YoutubeDL(self.ydl_opts) as ydl:
                return ydl.extract_info(url, download=False)
        except Exception as e:
            logger.error(f"yt-dlp extraction error: {e}")
            return None
    
    def _parse_metadata(self, info: Dict) -> Dict[str, Any]:
        """
        Parse yt-dlp info into structured metadata
        
        Args:
            info: Raw yt-dlp info dictionary
            
        Returns:
            Structured metadata dictionary
        """
        # Extract basic info
        title = info.get('title', 'Unknown Title')
        duration = info.get('duration', 0)
        thumbnail = info.get('thumbnail')
        uploader = info.get('uploader', 'Unknown')
        webpage_url = info.get('webpage_url', '')
        extractor = info.get('extractor_key', 'Unknown')
        
        # Extract available formats
        formats = info.get('formats', [])
        
        # Separate video and audio formats
        video_formats = []
        audio_formats = []
        
        for fmt in formats:
            format_id = fmt.get('format_id', '')
            ext = fmt.get('ext', '')
            filesize = fmt.get('filesize') or fmt.get('filesize_approx', 0)
            
            # Video formats
            if fmt.get('vcodec', 'none') != 'none' and fmt.get('height'):
                video_formats.append({
                    'format_id': format_id,
                    'height': fmt.get('height'),
                    'width': fmt.get('width'),
                    'ext': ext,
                    'filesize': filesize,
                    'fps': fmt.get('fps'),
                    'vcodec': fmt.get('vcodec'),
                    'acodec': fmt.get('acodec', 'none'),
                    'has_audio': fmt.get('acodec', 'none') != 'none',
                    'format_note': fmt.get('format_note', ''),
                    'tbr': fmt.get('tbr', 0)  # Total bitrate
                })
            
            # Audio formats
            elif fmt.get('acodec', 'none') != 'none' and fmt.get('vcodec', 'none') == 'none':
                audio_formats.append({
                    'format_id': format_id,
                    'ext': ext,
                    'filesize': filesize,
                    'acodec': fmt.get('acodec'),
                    'abr': fmt.get('abr', 0),  # Audio bitrate
                    'asr': fmt.get('asr', 0),  # Audio sample rate
                    'format_note': fmt.get('format_note', '')
                })
        
        # Sort video formats by height (quality)
        video_formats.sort(key=lambda x: x['height'], reverse=True)
        
        # Sort audio formats by bitrate
        audio_formats.sort(key=lambda x: x['abr'], reverse=True)
        
        # Format duration
        duration_str = self._format_duration(duration)
        
        return {
            'url': webpage_url,
            'title': sanitize_filename(title),
            'duration': duration,
            'duration_str': duration_str,
            'thumbnail': thumbnail,
            'uploader': uploader,
            'platform': extractor,
            'video_formats': video_formats,
            'audio_formats': audio_formats,
            'raw_info': info  # Keep raw info for download
        }
    
    def _format_duration(self, seconds: int) -> str:
        """
        Format duration in seconds to readable string
        
        Args:
            seconds: Duration in seconds
            
        Returns:
            Formatted duration string (HH:MM:SS or MM:SS)
        """
        if seconds <= 0:
            return "00:00"
        
        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        secs = seconds % 60
        
        if hours > 0:
            return f"{hours:02d}:{minutes:02d}:{secs:02d}"
        else:
            return f"{minutes:02d}:{secs:02d}"


# Global instance
metadata_extractor = MetadataExtractor()
