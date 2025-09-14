"""
Message Filtering Layer

Lazy filtering functions for message streams with support for author and time period filtering.
"""

import logging
from datetime import datetime
from typing import Dict, Generator, List, Optional

logger = logging.getLogger(__name__)


def filter_by_author(
    messages: Generator[Dict[str, Optional[str]], None, None], 
    author_names: str
) -> Generator[Dict[str, Optional[str]], None, None]:
    """
    Filter messages by author name(s).
    
    Args:
        messages: Generator yielding message dictionaries
        author_names: Comma-separated list of author names (case-insensitive)
        
    Yields:
        Message dictionaries from specified authors
    """
    # Parse author names and normalize them
    authors = [name.strip().lower() for name in author_names.split(',')]
    logger.debug(f"Filtering by authors: {authors}")
    
    filtered_count = 0
    total_count = 0
    
    for message in messages:
        total_count += 1
        author = message.get('from', '')
        
        if author and author.lower() in authors:
            filtered_count += 1
            yield message
    
    logger.info(f"Author filter: {filtered_count}/{total_count} messages matched")


def filter_by_period(
    messages: Generator[Dict[str, Optional[str]], None, None],
    start_date: datetime,
    end_date: datetime
) -> Generator[Dict[str, Optional[str]], None, None]:
    """
    Filter messages by time period.
    
    Args:
        messages: Generator yielding message dictionaries
        start_date: Start of the period (inclusive)
        end_date: End of the period (inclusive)
        
    Yields:
        Message dictionaries within the specified time period
    """
    logger.debug(f"Filtering by period: {start_date} to {end_date}")
    
    filtered_count = 0
    total_count = 0
    invalid_dates = 0
    
    for message in messages:
        total_count += 1
        date_str = message.get('date')
        
        if not date_str:
            continue
            
        try:
            # Parse the date string (expected to be ISO format from parser)
            if isinstance(date_str, str):
                message_date = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
            else:
                continue
            
            # Check if message date is within the period
            if start_date <= message_date <= end_date:
                filtered_count += 1
                yield message
                
        except (ValueError, AttributeError) as e:
            invalid_dates += 1
            logger.debug(f"Could not parse date '{date_str}': {e}")
            continue
    
    if invalid_dates > 0:
        logger.warning(f"Skipped {invalid_dates} messages with invalid dates")
    
    logger.info(f"Period filter: {filtered_count}/{total_count} messages matched")


def filter_by_author_and_period(
    messages: Generator[Dict[str, Optional[str]], None, None],
    author_names: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None
) -> Generator[Dict[str, Optional[str]], None, None]:
    """
    Combined filter for author and time period.
    
    This is more efficient than chaining individual filters when both are needed.
    
    Args:
        messages: Generator yielding message dictionaries
        author_names: Comma-separated list of author names (case-insensitive)
        start_date: Start of the period (inclusive)
        end_date: End of the period (inclusive)
        
    Yields:
        Message dictionaries matching all specified criteria
    """
    # Parse author names if provided
    authors = None
    if author_names:
        authors = [name.strip().lower() for name in author_names.split(',')]
        logger.debug(f"Combined filter - authors: {authors}")
    
    if start_date and end_date:
        logger.debug(f"Combined filter - period: {start_date} to {end_date}")
    
    filtered_count = 0
    total_count = 0
    invalid_dates = 0
    
    for message in messages:
        total_count += 1
        
        # Check author filter if specified
        if authors:
            author = message.get('from', '')
            if not author or author.lower() not in authors:
                continue
        
        # Check period filter if specified
        if start_date and end_date:
            date_str = message.get('date')
            if not date_str:
                continue
                
            try:
                if isinstance(date_str, str):
                    message_date = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
                else:
                    continue
                
                if not (start_date <= message_date <= end_date):
                    continue
                    
            except (ValueError, AttributeError) as e:
                invalid_dates += 1
                logger.debug(f"Could not parse date '{date_str}': {e}")
                continue
        
        filtered_count += 1
        yield message
    
    if invalid_dates > 0:
        logger.warning(f"Skipped {invalid_dates} messages with invalid dates")
    
    logger.info(f"Combined filter: {filtered_count}/{total_count} messages matched")


def filter_messages(
    messages: Generator[Dict[str, Optional[str]], None, None],
    author_names: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None
) -> Generator[Dict[str, Optional[str]], None, None]:
    """
    Main filtering function that applies all specified filters efficiently.
    
    Args:
        messages: Generator yielding message dictionaries
        author_names: Comma-separated list of author names (case-insensitive)
        start_date: Start of the period (inclusive)
        end_date: End of the period (inclusive)
        
    Yields:
        Message dictionaries matching all specified criteria
    """
    # If both filters are specified, use combined filter for efficiency
    if author_names and start_date and end_date:
        yield from filter_by_author_and_period(messages, author_names, start_date, end_date)
    
    # If only author filter is specified
    elif author_names:
        yield from filter_by_author(messages, author_names)
    
    # If only period filter is specified
    elif start_date and end_date:
        yield from filter_by_period(messages, start_date, end_date)
    
    # If no filters are specified, pass through all messages
    else:
        logger.info("No filters specified, processing all messages")
        count = 0
        for message in messages:
            count += 1
            yield message
        logger.info(f"Processed {count} messages without filtering")
