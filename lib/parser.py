"""
Telegram JSON Export Parser

Efficiently parse large Telegram JSON export files with optional streaming
for memory optimization.
"""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, Generator, Optional

import ijson
from tqdm import tqdm

logger = logging.getLogger(__name__)

# File size threshold to decide between streaming and full loading (500MB - for debugging)
STREAMING_THRESHOLD = 500 * 1024 * 1024


def get_file_size(file_path: Path) -> int:
    """Get file size in bytes."""
    return file_path.stat().st_size


def parse_message_date(date_str: str) -> Optional[datetime]:
    """Parse message date string to datetime object."""
    try:
        # Telegram export format: "2023-12-25T15:30:45"
        return datetime.fromisoformat(date_str.replace('Z', '+00:00'))
    except (ValueError, AttributeError):
        logger.debug(f"Could not parse date: {date_str}")
        return None


def extract_text_from_message(message: Dict) -> str:
    """
    Extract text content from a message, handling various message formats.
    
    Messages can contain text in different formats:
    - Simple string: {"text": "Hello world"}
    - List of text entities: {"text": [{"type": "plain", "text": "Hello"}, ...]}
    """
    text_content = message.get('text', '')
    
    if isinstance(text_content, str):
        return text_content
    elif isinstance(text_content, list):
        # Extract text from text entities
        text_parts = []
        for entity in text_content:
            if isinstance(entity, dict) and 'text' in entity:
                text_parts.append(entity['text'])
        return ''.join(text_parts)
    else:
        return str(text_content) if text_content else ''


def extract_media_info(message: Dict) -> Optional[Dict]:
    """
    Extract media information from voice and video messages.
    
    Args:
        message: Message dictionary from Telegram export
        
    Returns:
        Dictionary with media info or None if not a media message
    """
    media_type = message.get('media_type')
    
    if media_type in ('voice_message', 'video_message'):
        return {
            'type': media_type,
            'file_path': message.get('file', ''),
            'duration_seconds': message.get('duration_seconds', 0),
            'mime_type': message.get('mime_type', ''),
            'file_size': message.get('file_size', 0)
        }
    
    return None


def iter_messages_streaming(file_path: Path) -> Generator[Dict, None, None]:
    """
    Stream messages from large JSON files using ijson.
    
    Yields dictionaries with keys: date, from, text, media_info
    """
    logger.info(f"Using streaming parser for large file: {file_path}")
    
    try:
        with open(file_path, 'rb') as file:
            # Count total chats for progress bar
            try:
                with open(file_path, 'r', encoding='utf-8') as count_file:
                    data = json.load(count_file)
                    total_chats = len(data.get('chats', {}).get('list', []))
                    # Rough estimate of messages per chat (for progress bar)
                    estimated_messages = total_chats * 100
            except:
                estimated_messages = 10000  # Fallback estimate
            
            with tqdm(desc="Processing messages", unit="msg") as pbar:
                # Parse chats list
                parser = ijson.parse(file)
                current_path = []
                current_chat = {}
                current_message = {}
                message_count = 0
                
                for prefix, event, value in parser:
                    # Track our position in the JSON structure
                    if event == 'start_map':
                        current_path.append('map')
                    elif event == 'end_map':
                        # Check if we just finished a message
                        if len(current_path) >= 4 and current_path[-4:] == ['map', 'list', 'item', 'messages']:
                            if current_message.get('type') == 'message':
                                date_obj = parse_message_date(current_message.get('date', ''))
                                text = extract_text_from_message(current_message)
                                media_info = extract_media_info(current_message)
                                
                                # Include message if it has text content or is a voice/video message
                                if date_obj and (text.strip() or media_info):
                                    yield {
                                        'date': date_obj.isoformat(),
                                        'from': current_message.get('from'),
                                        'text': text,
                                        'media_info': media_info
                                    }
                                    message_count += 1
                                    pbar.update(1)
                            
                            current_message = {}
                        
                        if current_path:
                            current_path.pop()
                    
                    elif event == 'start_array':
                        current_path.append('array')
                    elif event == 'end_array':
                        if current_path:
                            current_path.pop()
                    
                    elif event in ('string', 'number', 'boolean'):
                        # Store message field values
                        if len(current_path) >= 2:
                            field_name = prefix.split('.')[-1]
                            if 'messages' in prefix and 'item' in prefix:
                                current_message[field_name] = value
                
                pbar.set_description(f"Processed {message_count} messages")
                logger.info(f"Streaming parser processed {message_count} messages")
    
    except Exception as e:
        logger.error(f"Error in streaming parser: {e}")
        raise


def iter_messages_full_load(file_path: Path) -> Generator[Dict, None, None]:
    """
    Load entire JSON file into memory and iterate through messages.
    
    Yields dictionaries with keys: date, from, text, media_info
    """
    logger.info(f"Using full-load parser for file: {file_path}")
    
    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            data = json.load(file)
        
        chats_list = data.get('chats', {}).get('list', [])
        total_messages = sum(len(chat.get('messages', [])) for chat in chats_list)
        
        with tqdm(total=total_messages, desc="Processing messages", unit="msg") as pbar:
            message_count = 0
            
            for chat in chats_list:
                chat_messages = chat.get('messages', [])
                
                for message in chat_messages:
                    if message.get('type') == 'message':
                        date_obj = parse_message_date(message.get('date', ''))
                        text = extract_text_from_message(message)
                        media_info = extract_media_info(message)
                        
                        # Include message if it has text content or is a voice/video message
                        if date_obj and (text.strip() or media_info):
                            yield {
                                'date': date_obj.isoformat(),
                                'from': message.get('from'),
                                'text': text,
                                'media_info': media_info
                            }
                            message_count += 1
                    
                    pbar.update(1)
            
            logger.info(f"Full-load parser processed {message_count} messages")
    
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON format: {e}")
        raise
    except Exception as e:
        logger.error(f"Error in full-load parser: {e}")
        raise


def iter_messages(file_path: Path) -> Generator[Dict, None, None]:
    """
    Parse Telegram JSON export and yield message dictionaries.
    
    Automatically chooses between streaming and full-load parsing based on file size.
    
    Args:
        file_path: Path to the JSON export file
        
    Yields:
        Dict with keys: date (str), from (str), text (str), media_info (dict|None)
        
    Raises:
        FileNotFoundError: If the file doesn't exist
        json.JSONDecodeError: If the file is not valid JSON
        Exception: For other parsing errors
    """
    if not file_path.exists():
        raise FileNotFoundError(f"Export file not found: {file_path}")
    
    file_size = get_file_size(file_path)
    logger.info(f"File size: {file_size / (1024*1024):.1f} MB")
    
    # Choose parsing strategy based on file size
    if file_size > STREAMING_THRESHOLD:
        yield from iter_messages_streaming(file_path)
    else:
        yield from iter_messages_full_load(file_path)
