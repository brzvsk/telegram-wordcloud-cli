"""
Voice and Video Message Transcription

Provides pluggable transcription backends for converting audio/video content to text.
Currently supports local Whisper models via faster-whisper library.
"""

import hashlib
import json
import logging
import os
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Dict, Optional, Union

logger = logging.getLogger(__name__)


class TranscriptionError(Exception):
    """Base exception for transcription errors."""
    pass


class TranscriptionResult:
    """Container for transcription results."""
    
    def __init__(self, text: str, language: str = None, confidence: float = None):
        self.text = text
        self.language = language
        self.confidence = confidence
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for serialization."""
        return {
            'text': self.text,
            'language': self.language,
            'confidence': self.confidence
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'TranscriptionResult':
        """Create from dictionary."""
        return cls(
            text=data['text'],
            language=data.get('language'),
            confidence=data.get('confidence')
        )


class TranscriberBase(ABC):
    """Abstract base class for transcribers."""
    
    @abstractmethod
    def transcribe(self, file_path: Path, language_hint: Optional[str] = None) -> TranscriptionResult:
        """
        Transcribe an audio/video file to text.
        
        Args:
            file_path: Path to the media file
            language_hint: Optional language hint (e.g., 'ru', 'en')
            
        Returns:
            TranscriptionResult with text and metadata
            
        Raises:
            TranscriptionError: If transcription fails
        """
        pass
    
    @abstractmethod
    def get_model_id(self) -> str:
        """Get a unique identifier for this transcriber configuration."""
        pass


class LocalWhisperTranscriber(TranscriberBase):
    """Local Whisper transcriber using faster-whisper."""
    
    def __init__(
        self,
        model_name: str = "base",
        device: str = "auto",
        compute_type: str = "auto",
        temperature: float = 0.0
    ):
        """
        Initialize local Whisper transcriber.
        
        Args:
            model_name: Whisper model size (tiny, base, small, medium, large-v3)
            device: Device to use ('cpu', 'cuda', 'auto')
            compute_type: Compute type ('int8', 'float16', 'float32', 'auto')
            temperature: Sampling temperature
        """
        self.model_name = model_name
        self.device = device
        self.compute_type = compute_type
        self.temperature = temperature
        self._model = None
        
        logger.info(f"Initialized LocalWhisperTranscriber with model={model_name}, device={device}")
    
    def _get_model(self):
        """Lazy load the Whisper model."""
        if self._model is None:
            try:
                from faster_whisper import WhisperModel
                import os
                
                # Set cache directory to avoid re-downloading
                cache_dir = os.path.expanduser("~/.cache/huggingface/hub")
                os.makedirs(cache_dir, exist_ok=True)
                
                self._model = WhisperModel(
                    self.model_name,
                    device=self.device,
                    compute_type=self.compute_type,
                    download_root=cache_dir
                )
                logger.info(f"Loaded Whisper model: {self.model_name}")
                
            except ImportError:
                raise TranscriptionError(
                    "faster-whisper is not installed. "
                    "Install it with: pip install faster-whisper"
                )
            except Exception as e:
                raise TranscriptionError(f"Failed to load Whisper model: {e}")
        
        return self._model
    
    def transcribe(self, file_path: Path, language_hint: Optional[str] = None) -> TranscriptionResult:
        """Transcribe audio/video file using local Whisper model."""
        if not file_path.exists():
            raise TranscriptionError(f"File not found: {file_path}")
        
        try:
            model = self._get_model()
            
            # Transcribe the file
            segments, info = model.transcribe(
                str(file_path),
                language=language_hint,
                temperature=self.temperature
            )
            
            # Combine all segments into single text
            text_parts = []
            for segment in segments:
                text_parts.append(segment.text.strip())
            
            full_text = " ".join(text_parts).strip()
            
            return TranscriptionResult(
                text=full_text,
                language=info.language if hasattr(info, 'language') else language_hint,
                confidence=info.language_probability if hasattr(info, 'language_probability') else None
            )
            
        except Exception as e:
            logger.error(f"Transcription failed for {file_path}: {e}")
            raise TranscriptionError(f"Failed to transcribe {file_path}: {e}")
    
    def get_model_id(self) -> str:
        """Get unique model identifier for caching."""
        return f"whisper-{self.model_name}-{self.device}-{self.compute_type}-{self.temperature}"


class TranscriptionCache:
    """Disk-based cache for transcription results."""
    
    def __init__(self, cache_dir: Optional[Path] = None):
        """
        Initialize transcription cache.
        
        Args:
            cache_dir: Directory to store cache files. If None, uses .transcription_cache
        """
        if cache_dir is None:
            cache_dir = Path.cwd() / ".transcription_cache"
        
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)
        
        logger.debug(f"Transcription cache directory: {self.cache_dir}")
    
    def _get_cache_key(self, file_path: Path, model_id: str, language_hint: Optional[str] = None) -> str:
        """Generate cache key for a file and transcription configuration."""
        # Get file hash
        try:
            with open(file_path, 'rb') as f:
                # Read first 64KB and last 64KB for efficient hashing of large files
                first_chunk = f.read(65536)
                f.seek(-min(65536, f.tell()), os.SEEK_END)
                last_chunk = f.read()
            
            file_hash = hashlib.sha256(first_chunk + last_chunk).hexdigest()[:16]
        except Exception:
            # Fallback to file stats if reading fails
            stat = file_path.stat()
            content = f"{file_path.name}-{stat.st_size}-{stat.st_mtime}"
            file_hash = hashlib.sha256(content.encode()).hexdigest()[:16]
        
        # Combine with model and language
        cache_content = f"{file_hash}-{model_id}-{language_hint or 'auto'}"
        cache_key = hashlib.sha256(cache_content.encode()).hexdigest()
        
        return cache_key
    
    def get(self, file_path: Path, model_id: str, language_hint: Optional[str] = None) -> Optional[TranscriptionResult]:
        """Get cached transcription result."""
        cache_key = self._get_cache_key(file_path, model_id, language_hint)
        cache_file = self.cache_dir / f"{cache_key}.json"
        
        if cache_file.exists():
            try:
                with open(cache_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    return TranscriptionResult.from_dict(data)
            except Exception as e:
                logger.warning(f"Failed to read cache file {cache_file}: {e}")
        
        return None
    
    def set(self, file_path: Path, model_id: str, result: TranscriptionResult, language_hint: Optional[str] = None):
        """Store transcription result in cache."""
        cache_key = self._get_cache_key(file_path, model_id, language_hint)
        cache_file = self.cache_dir / f"{cache_key}.json"
        
        try:
            with open(cache_file, 'w', encoding='utf-8') as f:
                json.dump(result.to_dict(), f, ensure_ascii=False, indent=2)
            logger.debug(f"Cached transcription for {file_path.name}")
        except Exception as e:
            logger.warning(f"Failed to write cache file {cache_file}: {e}")
    
    def clear(self):
        """Clear all cached transcriptions."""
        for cache_file in self.cache_dir.glob("*.json"):
            try:
                cache_file.unlink()
            except Exception as e:
                logger.warning(f"Failed to delete cache file {cache_file}: {e}")
        logger.info("Cleared transcription cache")


class TranscriptionService:
    """Main service for handling transcription with caching."""
    
    def __init__(
        self,
        transcriber: TranscriberBase,
        cache: Optional[TranscriptionCache] = None,
        use_cache: bool = True
    ):
        """
        Initialize transcription service.
        
        Args:
            transcriber: Transcriber backend to use
            cache: Cache instance (created automatically if None)
            use_cache: Whether to use caching
        """
        self.transcriber = transcriber
        self.use_cache = use_cache
        self.cache = cache or TranscriptionCache() if use_cache else None
        
        logger.info(f"TranscriptionService initialized with {transcriber.__class__.__name__}")
    
    def transcribe(
        self,
        file_path: Path,
        base_dir: Optional[Path] = None,
        language_hint: Optional[str] = None
    ) -> Optional[TranscriptionResult]:
        """
        Transcribe a media file with caching.
        
        Args:
            file_path: Path to media file (may be relative)
            base_dir: Base directory to resolve relative paths
            language_hint: Optional language hint
            
        Returns:
            TranscriptionResult or None if transcription failed
        """
        # Resolve relative path if base directory provided
        if not file_path.is_absolute() and base_dir:
            full_path = base_dir / file_path
        else:
            full_path = file_path
        
        if not full_path.exists():
            logger.warning(f"Media file not found: {full_path}")
            return None
        
        model_id = self.transcriber.get_model_id()
        
        # Check cache first
        if self.cache:
            cached_result = self.cache.get(full_path, model_id, language_hint)
            if cached_result:
                logger.debug(f"Cache hit for {full_path.name}")
                return cached_result
        
        # Transcribe
        try:
            result = self.transcriber.transcribe(full_path, language_hint)
            
            # Cache result
            if self.cache:
                self.cache.set(full_path, model_id, result, language_hint)
            
            return result
            
        except TranscriptionError as e:
            logger.error(f"Transcription failed for {full_path.name}: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error transcribing {full_path.name}: {e}")
            return None


def create_transcriber(transcriber_type: str = "local", **kwargs) -> TranscriberBase:
    """
    Factory function to create transcriber instances.
    
    Args:
        transcriber_type: Type of transcriber ('local')
        **kwargs: Additional configuration for the transcriber
        
    Returns:
        Configured transcriber instance
    """
    if transcriber_type == "local":
        return LocalWhisperTranscriber(**kwargs)
    else:
        raise ValueError(f"Unknown transcriber type: {transcriber_type}")
