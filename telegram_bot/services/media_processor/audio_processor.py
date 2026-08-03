import asyncio
from pathlib import Path
from typing import Optional
from utils.logger import get_logger

logger = get_logger(__name__)


class AudioProcessor:
    """
    Processes audio files using FFmpeg
    """
    
    async def convert_to_mp3(
        self,
        input_path: Path,
        output_path: Path,
        bitrate: str = "192k"
    ) -> bool:
        """
        Convert audio file to MP3 format
        
        Args:
            input_path: Input audio file
            output_path: Output MP3 file
            bitrate: Audio bitrate (default: 192k)
            
        Returns:
            True if successful, False otherwise
        """
        try:
            logger.info(f"Converting to MP3: {input_path.name}")
            
            cmd = [
                'ffmpeg',
                '-i', str(input_path),
                '-vn',  # No video
                '-acodec', 'libmp3lame',  # MP3 codec
                '-b:a', bitrate,  # Audio bitrate
                '-ar', '44100',   # Sample rate
                '-y',  # Overwrite
                str(output_path)
            ]
            
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode == 0 and output_path.exists():
                logger.info("Audio converted to MP3 successfully")
                return True
            else:
                logger.error(f"FFmpeg audio conversion failed: {stderr.decode()}")
                return False
                
        except Exception as e:
            logger.error(f"Error converting to MP3: {e}")
            return False
    
    async def extract_audio_from_video(
        self,
        video_path: Path,
        output_path: Path
    ) -> bool:
        """
        Extract audio from video file
        
        Args:
            video_path: Input video file
            output_path: Output audio file
            
        Returns:
            True if successful
        """
        try:
            logger.info(f"Extracting audio from: {video_path.name}")
            
            cmd = [
                'ffmpeg',
                '-i', str(video_path),
                '-vn',  # No video
                '-acodec', 'libmp3lame',
                '-b:a', '192k',
                '-y',
                str(output_path)
            ]
            
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode == 0:
                logger.info("Audio extracted successfully")
                return True
            else:
                logger.error(f"Audio extraction failed: {stderr.decode()}")
                return False
                
        except Exception as e:
            logger.error(f"Error extracting audio: {e}")
            return False
    
    async def get_audio_info(self, audio_path: Path) -> Optional[dict]:
        """
        Get audio file information
        
        Args:
            audio_path: Path to audio file
            
        Returns:
            Dictionary with audio info or None
        """
        try:
            cmd = [
                'ffprobe',
                '-v', 'quiet',
                '-print_format', 'json',
                '-show_format',
                '-show_streams',
                str(audio_path)
            ]
            
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode == 0:
                import json
                return json.loads(stdout.decode())
            
            return None
            
        except Exception as e:
            logger.error(f"Error getting audio info: {e}")
            return None


# Global instance
audio_processor = AudioProcessor()
