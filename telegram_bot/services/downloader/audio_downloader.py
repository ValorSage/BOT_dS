import asyncio
from pathlib import Path
from typing import Optional, Callable
import yt_dlp
from utils.logger import get_logger
from config.settings import settings

logger = get_logger(__name__)


class AudioDownloader:
    """
    Downloads audio files using yt-dlp
    """
    
    def __init__(self):
        self.timeout = settings.download_timeout_seconds
    
    async def download_audio(
        self,
        url: str,
        output_dir: Path,
        filename: str,
        progress_callback: Optional[Callable] = None
    ) -> Optional[Path]:
        """
        Download best available audio
        
        Args:
            url: Video URL
            output_dir: Output directory
            filename: Output filename (without extension)
            progress_callback: Optional callback for progress updates
            
        Returns:
            Path to downloaded audio file or None if failed
        """
        try:
            logger.info(f"Starting audio download: {filename}")
            
            output_template = str(output_dir / f"{filename}.%(ext)s")
            
            ydl_opts = {
                'format': 'bestaudio/best',
                'outtmpl': output_template,
                'quiet': False,
                'no_warnings': False,
                'postprocessors': [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192',
                }],
                'progress_hooks': [self._create_progress_hook(progress_callback)] if progress_callback else [],
            }
            
            # Download in thread pool
            result = await asyncio.wait_for(
                asyncio.to_thread(self._download, url, ydl_opts),
                timeout=self.timeout
            )
            
            if result:
                logger.info(f"Audio download completed: {result}")
                return result
            
            logger.error("Audio download failed")
            return None
            
        except asyncio.TimeoutError:
            logger.error(f"Audio download timeout after {self.timeout}s")
            return None
        except Exception as e:
            logger.error(f"Audio download error: {e}")
            return None
    
    async def download_audio_format(
        self,
        url: str,
        format_id: str,
        output_dir: Path,
        filename: str,
        progress_callback: Optional[Callable] = None
    ) -> Optional[Path]:
        """
        Download specific audio format
        
        Args:
            url: Video URL
            format_id: Specific audio format ID
            output_dir: Output directory
            filename: Output filename
            progress_callback: Optional progress callback
            
        Returns:
            Path to downloaded file or None
        """
        try:
            logger.info(f"Starting audio format download: {format_id}")
            
            output_template = str(output_dir / f"{filename}.%(ext)s")
            
            ydl_opts = {
                'format': format_id,
                'outtmpl': output_template,
                'quiet': False,
                'no_warnings': False,
                'progress_hooks': [self._create_progress_hook(progress_callback)] if progress_callback else [],
            }
            
            result = await asyncio.wait_for(
                asyncio.to_thread(self._download, url, ydl_opts),
                timeout=self.timeout
            )
            
            if result:
                logger.info(f"Audio format download completed: {result}")
                return result
            
            return None
            
        except Exception as e:
            logger.error(f"Audio format download error: {e}")
            return None
    
    def _download(self, url: str, ydl_opts: dict) -> Optional[Path]:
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
                    # For audio with postprocessing, the extension might change
                    filename = ydl.prepare_filename(info)
                    path = Path(filename)
                    
                    # Check if mp3 file exists (after postprocessing)
                    mp3_path = path.with_suffix('.mp3')
                    if mp3_path.exists():
                        return mp3_path
                    
                    return path if path.exists() else None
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
audio_downloader = AudioDownloader()
