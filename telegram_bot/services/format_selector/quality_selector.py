from typing import List, Dict, Tuple, Optional
from config.constants import QUALITY_LABELS
from utils.logger import get_logger

logger = get_logger(__name__)


class QualitySelector:
    """
    Handles video quality selection and format matching
    """
    
    @staticmethod
    def get_available_qualities(video_formats: List[Dict]) -> List[Tuple[str, str, bool]]:
        """
        Get list of available video qualities
        
        Args:
            video_formats: List of video format dictionaries
            
        Returns:
            List of tuples (height_str, label, has_audio)
        """
        if not video_formats:
            return []
        
        # Group formats by height
        quality_map = {}
        for fmt in video_formats:
            height = fmt['height']
            height_str = str(height)
            
            # Only add if not already present or if this one has better properties
            if height_str not in quality_map:
                quality_map[height_str] = fmt
            else:
                # Prefer formats with higher bitrate
                if fmt.get('tbr', 0) > quality_map[height_str].get('tbr', 0):
                    quality_map[height_str] = fmt
        
        # Create list of available qualities
        qualities = []
        for height_str, fmt in quality_map.items():
            label = QUALITY_LABELS.get(height_str, f"{height_str}p")
            has_audio = fmt.get('has_audio', False)
            qualities.append((height_str, label, has_audio))
        
        # Sort by height (descending)
        qualities.sort(key=lambda x: int(x[0]), reverse=True)
        
        return qualities
    
    @staticmethod
    def select_format(video_formats: List[Dict], target_height: str) -> Optional[Dict]:
        """
        Select the best format for given height
        
        Args:
            video_formats: List of video format dictionaries
            target_height: Target height as string (e.g., "1080")
            
        Returns:
            Selected format dictionary or None
        """
        target_height_int = int(target_height)
        
        # Filter formats by target height
        matching_formats = [
            fmt for fmt in video_formats 
            if fmt['height'] == target_height_int
        ]
        
        if not matching_formats:
            return None
        
        # Select best format (highest bitrate, prefer mp4)
        best_format = max(
            matching_formats,
            key=lambda x: (
                x['ext'] == 'mp4',  # Prefer mp4
                x.get('tbr', 0),     # Higher bitrate
                x.get('has_audio', False)  # Prefer with audio
            )
        )
        
        return best_format
    
    @staticmethod
    def select_best_audio(audio_formats: List[Dict]) -> Optional[Dict]:
        """
        Select the best audio format
        
        Args:
            audio_formats: List of audio format dictionaries
            
        Returns:
            Best audio format or None
        """
        if not audio_formats:
            return None
        
        # Prefer m4a or webm, highest bitrate
        best_audio = max(
            audio_formats,
            key=lambda x: (
                x['ext'] in ['m4a', 'webm'],
                x.get('abr', 0)
            )
        )
        
        return best_audio
    
    @staticmethod
    def needs_merge(video_format: Dict) -> bool:
        """
        Check if video format needs to be merged with audio
        
        Args:
            video_format: Video format dictionary
            
        Returns:
            True if merge is needed
        """
        return not video_format.get('has_audio', False)


# Global instance
quality_selector = QualitySelector()
