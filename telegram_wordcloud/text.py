"""
Text Processing and Part-of-Speech Filtering

Process raw message text, extract tokens, normalize them, and filter by part-of-speech.
Focused on Russian language processing using pymorphy3 and NLTK.
"""

import logging
import re
import string
from pathlib import Path
from typing import Dict, Generator, List, Optional, Set

import nltk
import pymorphy3
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize
from tqdm import tqdm

logger = logging.getLogger(__name__)

# Global instances (initialized on first use)
_morph_analyzer = None
_stopwords_set = None
_punkt_downloaded = False


def ensure_nltk_data() -> None:
    """Download required NLTK data if not present."""
    global _punkt_downloaded
    
    if not _punkt_downloaded:
        logger.info("Downloading NLTK data (punkt, stopwords)...")
        try:
            nltk.data.find('tokenizers/punkt')
            nltk.data.find('corpora/stopwords')
        except LookupError:
            nltk.download('punkt', quiet=True)
            nltk.download('stopwords', quiet=True)
        
        _punkt_downloaded = True
        logger.debug("NLTK data ready")


def get_morph_analyzer() -> pymorphy3.MorphAnalyzer:
    """Get singleton morphological analyzer instance."""
    global _morph_analyzer
    
    if _morph_analyzer is None:
        logger.debug("Initializing Russian morphological analyzer...")
        _morph_analyzer = pymorphy3.MorphAnalyzer()
    
    return _morph_analyzer


def get_stopwords_set(exclude_words_file: Optional[Path] = None) -> Set[str]:
    """
    Get combined set of stopwords from NLTK and optional exclude file.
    
    Args:
        exclude_words_file: Optional path to file with additional words to exclude
        
    Returns:
        Set of normalized stopwords
    """
    global _stopwords_set
    
    # Initialize base stopwords if not done yet
    if _stopwords_set is None:
        ensure_nltk_data()
        
        # Russian and English stopwords from NLTK
        try:
            russian_stops = set(stopwords.words("russian"))
        except LookupError:
            logger.warning("Russian stopwords not available, using empty set")
            russian_stops = set()
        
        try:
            english_stops = set(stopwords.words("english"))
        except LookupError:
            logger.warning("English stopwords not available, using empty set")
            english_stops = set()
        
        # Common words from the original notebook
        custom_stops = {
            'это', 'привет', 'день', 'вопрос', 'час', 'минута', 'ахах', 'ахи', 
            'ахахи', 'год', 'че', 'месяц', 'норма', 'неделя', 'что', 'всё', 
            'ока', 'мб', 'который', 'тип', 'свой', 'говорить', 'сказать', 
            'думать', 'человек', 'ещё', 'весь', 'лицо', 'время', 'мочь', 
            'знать', 'видеть', 'делать', 'сделать', 'начать', 'хотеть'
        }
        
        _stopwords_set = russian_stops | english_stops | custom_stops
        logger.debug(f"Base stopwords loaded: {len(_stopwords_set)} words")
    
    # Add words from exclude file if provided
    result_set = _stopwords_set.copy()
    
    if exclude_words_file and exclude_words_file.exists():
        try:
            with open(exclude_words_file, 'r', encoding='utf-8') as f:
                exclude_words = {line.strip().lower() for line in f if line.strip()}
            result_set.update(exclude_words)
            logger.info(f"Added {len(exclude_words)} words from exclude file")
        except Exception as e:
            logger.warning(f"Could not read exclude words file: {e}")
    
    return result_set


def clean_token(token: str) -> Optional[str]:
    """
    Clean and normalize a single token.
    
    Args:
        token: Raw token string
        
    Returns:
        Cleaned token or None if token should be discarded
    """
    if not token or len(token) < 2:
        return None
    
    # Convert to lowercase
    token = token.lower()
    
    # Remove punctuation and special characters
    spec_chars = string.punctuation + '«»\t—…''""'
    token = ''.join(ch for ch in token if ch not in spec_chars)
    
    # Remove digits
    token = ''.join(ch for ch in token if not ch.isdigit())
    
    # Check if anything remains
    if not token or len(token) < 2:
        return None
    
    # Remove tokens that are just whitespace or special chars
    if not re.search(r'[а-яё]', token) and not re.search(r'[a-z]', token):
        return None
    
    return token.strip()


def get_pos_types(word_types: str) -> Set[str]:
    """
    Convert CLI word types argument to pymorphy2 POS tags.
    
    Args:
        word_types: CLI argument (nouns, adjectives, verbs, all)
        
    Returns:
        Set of POS tags to include
    """
    pos_mapping = {
        'nouns': {'NOUN'},
        'adjectives': {'ADJF', 'ADJS'},
        'verbs': {'VERB', 'INFN'},
        'all': {'NOUN', 'ADJF', 'ADJS', 'VERB', 'INFN'}
    }
    
    return pos_mapping.get(word_types, {'NOUN'})


def extract_tokens_from_text(text: str) -> List[str]:
    """
    Extract tokens from text using NLTK tokenizer.
    
    Args:
        text: Raw text string
        
    Returns:
        List of raw tokens
    """
    ensure_nltk_data()
    
    try:
        tokens = word_tokenize(text)
        return tokens
    except Exception as e:
        logger.debug(f"Tokenization error: {e}")
        # Fallback to simple splitting
        return text.split()


def process_text(
    messages: Generator[Dict, None, None],
    word_types: str = 'nouns',
    exclude_words_file: Optional[Path] = None,
    transcription_service=None,
    export_base_dir: Optional[Path] = None,
    language_hint: Optional[str] = None,
    include_text: bool = True,
    include_voice: bool = True,
    include_video: bool = True
) -> Generator[str, None, None]:
    """
    Process message text and yield cleaned, normalized tokens.
    
    Args:
        messages: Generator yielding message dictionaries
        word_types: Part-of-speech types to include (nouns, adjectives, verbs, all)
        exclude_words_file: Optional path to file with words to exclude
        transcription_service: Optional transcription service for voice/video messages
        export_base_dir: Base directory for resolving relative media file paths
        language_hint: Language hint for transcription (e.g., 'ru', 'en')
        include_text: Whether to include text messages
        include_voice: Whether to include voice messages (requires transcription_service)
        include_video: Whether to include video messages (requires transcription_service)
        
    Yields:
        Cleaned and normalized tokens
    """
    logger.info(f"Processing text with word types: {word_types}")
    if transcription_service:
        logger.info(f"Transcription enabled - voice: {include_voice}, video: {include_video}")
    
    # Initialize components
    morph = get_morph_analyzer()
    stopwords_set = get_stopwords_set(exclude_words_file)
    allowed_pos = get_pos_types(word_types)
    
    total_tokens = 0
    valid_tokens = 0
    processed_messages = 0
    text_messages = 0
    voice_messages = 0
    video_messages = 0
    transcription_failures = 0
    
    # First pass: collect all text messages and identify media messages to transcribe
    messages_list = list(messages)  # Convert generator to list to avoid consuming it
    logger.info(f"Loaded {len(messages_list)} messages after filtering")
    
    all_texts = []
    media_to_transcribe = []
    
    for message in messages_list:
        processed_messages += 1
        
        # Handle text messages
        text = message.get('text', '')
        if include_text and text and text.strip():
            all_texts.append(text)
            text_messages += 1
        
        # Collect media messages for transcription
        media_info = message.get('media_info')
        if media_info and transcription_service:
            media_type = media_info.get('type')
            
            if (media_type == 'voice_message' and include_voice) or \
               (media_type == 'video_message' and include_video):
                
                file_path = Path(media_info.get('file_path', ''))
                media_to_transcribe.append((file_path, media_type))
    
    # Second pass: transcribe media files with progress bar
    if media_to_transcribe:
        logger.info(f"Transcribing {len(media_to_transcribe)} media files...")
        
        with tqdm(total=len(media_to_transcribe), desc="Transcribing media", unit="file") as pbar:
            for file_path, media_type in media_to_transcribe:
                try:
                    transcription_result = transcription_service.transcribe(
                        file_path, 
                        base_dir=export_base_dir,
                        language_hint=language_hint
                    )
                    
                    if transcription_result and transcription_result.text.strip():
                        all_texts.append(transcription_result.text)
                        if media_type == 'voice_message':
                            voice_messages += 1
                        else:
                            video_messages += 1
                        logger.debug(f"Transcribed {media_type}: {file_path.name}")
                    else:
                        transcription_failures += 1
                        logger.warning(f"Empty transcription for {file_path.name}")
                        
                except Exception as e:
                    transcription_failures += 1
                    logger.error(f"Transcription failed for {file_path.name}: {e}")
                
                pbar.update(1)
    
    logger.info(f"Processing {len(all_texts)} text segments from {processed_messages} messages")
    logger.info(f"  - Text messages: {text_messages}")
    logger.info(f"  - Voice messages: {voice_messages}")
    logger.info(f"  - Video messages: {video_messages}")
    if transcription_failures > 0:
        logger.warning(f"  - Transcription failures: {transcription_failures}")
    
    with tqdm(total=len(all_texts), desc="Processing text", unit="msg") as pbar:
        for text in all_texts:
            # Extract tokens from text
            raw_tokens = extract_tokens_from_text(text)
            
            for token in raw_tokens:
                total_tokens += 1
                
                # Clean the token
                cleaned_token = clean_token(token)
                if not cleaned_token:
                    continue
                
                # Skip if it's a stopword
                if cleaned_token in stopwords_set:
                    continue
                
                # Analyze morphology
                try:
                    parsed = morph.parse(cleaned_token)[0]
                    
                    # Check if POS matches our filter
                    if any(pos in str(parsed.tag) for pos in allowed_pos):
                        normal_form = parsed.normal_form
                        
                        # Final check that normal form isn't a stopword
                        if normal_form not in stopwords_set and len(normal_form) >= 2:
                            valid_tokens += 1
                            yield normal_form
                
                except Exception as e:
                    logger.debug(f"Morphology error for token '{cleaned_token}': {e}")
                    continue
            
            pbar.update(1)
    
    logger.info(f"Text processing completed: {valid_tokens}/{total_tokens} tokens kept")
    logger.info(f"  - From {text_messages} text messages, {voice_messages} voice messages, {video_messages} video messages")


def analyze_text_stats(
    messages: Generator[Dict, None, None]
) -> Dict[str, int]:
    """
    Analyze basic text statistics without full processing.
    
    Args:
        messages: Generator yielding message dictionaries
        
    Returns:
        Dictionary with basic statistics
    """
    stats = {
        'total_messages': 0,
        'messages_with_text': 0,
        'total_characters': 0,
        'total_words': 0
    }
    
    for message in messages:
        stats['total_messages'] += 1
        text = message.get('text', '')
        
        if text and text.strip():
            stats['messages_with_text'] += 1
            stats['total_characters'] += len(text)
            stats['total_words'] += len(text.split())
    
    return stats
