import asyncio
from pathlib import Path
from typing import Optional, Dict, Callable
import yt_dlp
from utils.logger import get_logger
from config.settings import settings

logger = get_logger(__name__)


class VideoDownloader:
    """
    Downloads video files using yt-dlp
    """
    
    def __init__(self):
        self.timeout = settings.download_timeout_seconds
    
    async def download_video(
        self,
        url: str,
        format_id: str,
        output_dir: Path,
        filename: str,
        progress_callback: Optional[Callable] = None
    ) -> Optional[Path]:
        """
        Download video in specified format
        
        Args:
            url: Video URL
            format_id: Format ID to download
            output_dir: Output directory
            filename: Output filename (without extension)
            progress_callback: Optional callback for progress updates
            
        Returns:
            Path to downloaded file or None if failed
        """
        try:
            logger.info(f"Starting video download: {filename}")
            
            output_template = str(output_dir / f"{filename}.%(ext)s")
            
            ydl_opts = {
                'format': format_id,
                'outtmpl': output_template,
                'quiet': False,
                'no_warnings': False,
                'progress_hooks': [self._create_progress_hook(progress_callback)] if progress_callback else [],
            }
            
            # Download in thread pool
            result = await asyncio.wait_for(
                asyncio.to_thread(self._download, url, ydl_opts),
                timeout=self.timeout
            )
            
            if result:
                logger.info(f"Video download completed: {result}")
                return result
            
            logger.error("Video download failed")
            return None
            
        except asyncio.TimeoutError:
            logger.error(f"Video download timeout after {self.timeout}s")
            return None
        except Exception as e:
            logger.error(f"Video download error: {e}")
            return None
    
    async def download_with_audio(
        self,
        url: str,
        video_format_id: str,
        audio_format_id: str,
        output_dir: Path,
        filename: str,
        progress_callback: Optional[Callable] = None
    ) -> Optional[tuple[Path, Path]]:
        """
        Download video and audio separately
        
        Args:
            url: Video URL
            video_format_id: Video format ID
            audio_format_id: Audio format ID
            output_dir: Output directory
            filename: Base filename
            progress_callback: Optional progress callback
            
        Returns:
            Tuple of (video_path, audio_path) or None if failed
        """
        try:
            logger.info(f"Starting separate video+audio download: {filename}")
            
            # Download video
            video_path = await self.download_video(
                url,
                video_format_id,
                output_dir,
                f"{filename}_video",
                progress_callback
            )
            
            if not video_path:
                return None
            
            # Download audio
            audio_output = str(output_dir / f"{filename}_audio.%(ext)s")
            ydl_opts = {
                'format': audio_format_id,
                'outtmpl': audio_output,
                'quiet': False,
                'no_warnings': False,
            }
            
            audio_path = await asyncio.wait_for(
                asyncio.to_thread(self._download, url, ydl_opts),
                timeout=self.timeout
            )
            
            if not audio_path:
                return None
            
            logger.info(f"Video+Audio download completed")
            return (video_path, audio_path)
            
        except Exception as e:
            logger.error(f"Video+Audio download error: {e}")
            return None
    
    def _download(self, url: str, ydl_opts: Dict) -> Optional[Path]:
        """
        Perform actual download (blocking)
        
        Args:
            url: Video URL
            ydl_opts: yt-dlp options
            
        Returns:
            Path to downloaded file or None
        """
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                
                # Get the downloaded file path
                if 'requested_downloads' in info:
                    filepath = info['requested_downloads'][0]['filepath']
                    return Path(filepath)
                else:
                    # Fallback: construct path from template
                    filename = ydl.prepare_filename(info)
                    return Path(filename)
        except Exception as e:
            logger.error(f"Download execution error: {e}")
            return None
    
    def _create_progress_hook(self, callback: Callable):
        """
        Create progress hook for yt-dlp
        
        Args:
            callback: Progress callback function
            
        Returns:
            Progress hook function
        """
        def progress_hook(d):
            if d['status'] == 'downloading':
                try:
                    total = d.get('total_bytes') or d.get('total_bytes_estimate', 0)
                    downloaded = d.get('downloaded_bytes', 0)
                    
                    if total > 0:
                        percent = (downloaded / total) * 100
                        asyncio.create_task(callback(percent, downloaded, total))
                except Exception:
                    pass
        
        return progress_hook


# Global instance
video_downloader = VideoDownloader()
