import asyncio
from pathlib import Path
from typing import Optional
from utils.logger import get_logger

logger = get_logger(__name__)


class VideoProcessor:
    """
    Processes video files using FFmpeg
    """
    
    async def merge_video_audio(
        self,
        video_path: Path,
        audio_path: Path,
        output_path: Path
    ) -> bool:
        """
        Merge video and audio files into single file
        
        Args:
            video_path: Path to video file
            audio_path: Path to audio file
            output_path: Path for output file
            
        Returns:
            True if successful, False otherwise
        """
        try:
            logger.info(f"Merging video and audio: {output_path.name}")
            
            # FFmpeg command to merge video and audio
            cmd = [
                'ffmpeg',
                '-i', str(video_path),
                '-i', str(audio_path),
                '-c:v', 'copy',  # Copy video codec (no re-encoding)
                '-c:a', 'aac',   # Encode audio to AAC
                '-b:a', '192k',  # Audio bitrate
                '-movflags', '+faststart',  # Enable streaming
                '-y',  # Overwrite output file
                str(output_path)
            ]
            
            # Run FFmpeg
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode == 0 and output_path.exists():
                logger.info("Video and audio merged successfully")
                return True
            else:
                logger.error(f"FFmpeg merge failed: {stderr.decode()}")
                return False
                
        except Exception as e:
            logger.error(f"Error merging video and audio: {e}")
            return False
    
    async def convert_to_mp4(
        self,
        input_path: Path,
        output_path: Path
    ) -> bool:
        """
        Convert video to MP4 format
        
        Args:
            input_path: Input video file
            output_path: Output MP4 file
            
        Returns:
            True if successful
        """
        try:
            logger.info(f"Converting to MP4: {input_path.name}")
            
            cmd = [
                'ffmpeg',
                '-i', str(input_path),
                '-c:v', 'libx264',  # H.264 video codec
                '-preset', 'fast',   # Encoding speed
                '-crf', '23',        # Quality (lower = better)
                '-c:a', 'aac',       # AAC audio
                '-b:a', '192k',
                '-movflags', '+faststart',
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
                logger.info("Video converted to MP4 successfully")
                return True
            else:
                logger.error(f"FFmpeg conversion failed: {stderr.decode()}")
                return False
                
        except Exception as e:
            logger.error(f"Error converting to MP4: {e}")
            return False
    
    async def get_video_info(self, video_path: Path) -> Optional[dict]:
        """
        Get video file information using FFprobe
        
        Args:
            video_path: Path to video file
            
        Returns:
            Dictionary with video info or None
        """
        try:
            cmd = [
                'ffprobe',
                '-v', 'quiet',
                '-print_format', 'json',
                '-show_format',
                '-show_streams',
                str(video_path)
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
            logger.error(f"Error getting video info: {e}")
            return None


# Global instance
video_processor = VideoProcessor()
