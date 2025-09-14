#!/usr/bin/env python3
"""
Telegram Word Cloud Generator CLI

Generate word clouds from Telegram export data with filtering by author, time period,
and part-of-speech types.
"""

import argparse
import logging
import sys
from pathlib import Path
from typing import Optional

from .parser import iter_messages
from .period import parse_period
from .filters import filter_messages
from .text import process_text
from .frequency import analyze_frequency
from .wordcloud import generate_wordcloud


def setup_logging(log_level: str) -> None:
    """Configure logging based on the specified level."""
    numeric_level = getattr(logging, log_level.upper(), None)
    if not isinstance(numeric_level, int):
        raise ValueError(f'Invalid log level: {log_level}')
    
    logging.basicConfig(
        level=numeric_level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )


def create_parser() -> argparse.ArgumentParser:
    """Create and configure the argument parser."""
    parser = argparse.ArgumentParser(
        prog='tg-wordcloud',
        description='Generate word clouds from Telegram export data',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Basic usage
  %(prog)s -i export.json -o my_wordcloud

  # Filter by author and year
  %(prog)s -i export.json -a "John Doe" -p 2024 -o john_2024

  # Filter by date range with custom word types
  %(prog)s -i export.json -p "2023-2024" -w "nouns,adjectives" -o recent_words

  # Use custom exclude words
  %(prog)s -i export.json -e exclude_words.txt -o filtered_words
        """
    )
    
    # Required arguments
    parser.add_argument(
        '-i', '--input',
        type=Path,
        required=True,
        help='Path to Telegram JSON export file'
    )
    
    # Optional arguments
    parser.add_argument(
        '-o', '--output',
        type=str,
        default='output',
        help='Output prefix for generated files (default: output)'
    )
    
    parser.add_argument(
        '-e', '--exclude-words',
        type=Path,
        help='Path to text file containing words to exclude (one per line)'
    )
    
    parser.add_argument(
        '-p', '--period',
        type=str,
        help='Time period filter (e.g., "2024", "2023-2024", "2024-01", "Jan-2024")'
    )
    
    parser.add_argument(
        '-a', '--author',
        type=str,
        help='Filter messages by author name (case-insensitive, supports comma-separated list)'
    )
    
    parser.add_argument(
        '-w', '--word-types',
        type=str,
        default='nouns',
        choices=['nouns', 'adjectives', 'verbs', 'all'],
        help='Part-of-speech types to include (default: nouns)'
    )
    
    parser.add_argument(
        '--log-level',
        type=str,
        default='INFO',
        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'],
        help='Set logging level (default: INFO)'
    )
    
    # Media processing options
    parser.add_argument(
        '--include-text',
        action='store_true',
        help='Include text messages (default: True unless --no-text specified)'
    )
    
    parser.add_argument(
        '--no-text',
        action='store_true',
        help='Exclude text messages'
    )
    
    parser.add_argument(
        '--include-voice',
        action='store_true', 
        help='Include voice messages via transcription (default: True unless --no-voice specified)'
    )
    
    parser.add_argument(
        '--no-voice',
        action='store_true',
        help='Exclude voice messages'
    )
    
    parser.add_argument(
        '--include-video',
        action='store_true',
        help='Include video messages via transcription (default: True unless --no-video specified)'
    )
    
    parser.add_argument(
        '--no-video',
        action='store_true',
        help='Exclude video messages'
    )
    
    parser.add_argument(
        '--skip-transcription',
        action='store_true',
        help='Skip transcription (only process cached transcripts)'
    )
    
    # Transcription options
    parser.add_argument(
        '--transcriber',
        type=str,
        default='local',
        choices=['local'],
        help='Transcription backend to use (default: local)'
    )
    
    parser.add_argument(
        '--model-name',
        type=str,
        default='base',
        help='Whisper model name (tiny, base, small, medium, large-v3) (default: base)'
    )
    
    parser.add_argument(
        '--language',
        type=str,
        help='Language hint for transcription (e.g., ru, en)'
    )
    
    parser.add_argument(
        '--cache-dir',
        type=Path,
        help='Directory for transcription cache (default: .transcription_cache)'
    )
    
    parser.add_argument(
        '--no-cache',
        action='store_true',
        help='Disable transcription caching'
    )
    
    return parser


def validate_args(args: argparse.Namespace) -> None:
    """Validate command line arguments."""
    if not args.input.exists():
        raise FileNotFoundError(f"Input file not found: {args.input}")
    
    if args.exclude_words and not args.exclude_words.exists():
        raise FileNotFoundError(f"Exclude words file not found: {args.exclude_words}")


def main() -> int:
    """Main entry point for the CLI."""
    parser = create_parser()
    args = parser.parse_args()
    
    try:
        # Setup logging
        setup_logging(args.log_level)
        logger = logging.getLogger(__name__)
        
        # Validate arguments
        validate_args(args)
        
        logger.info(f"Starting word cloud generation from {args.input}")
        
        # Parse period if provided
        period_filter = None
        if args.period:
            try:
                period_filter = parse_period(args.period)
                logger.info(f"Time period: {period_filter[0]} to {period_filter[1]}")
            except ValueError as e:
                logger.error(f"Invalid period format: {e}")
                return 1
        
        # Parse messages
        logger.info("Loading messages from export file...")
        messages = iter_messages(args.input)
        
        # Apply filters
        messages = filter_messages(
            messages,
            author_names=args.author,
            start_date=period_filter[0] if period_filter else None,
            end_date=period_filter[1] if period_filter else None
        )
        
        # Determine which message types to include
        include_text = args.include_text or not args.no_text
        include_voice = args.include_voice or not args.no_voice
        include_video = args.include_video or not args.no_video
        
        # If no explicit flags, default to all
        if not any([args.include_text, args.no_text, args.include_voice, args.no_voice, 
                   args.include_video, args.no_video]):
            include_text = include_voice = include_video = True
        
        logger.info(f"Processing: text={include_text}, voice={include_voice}, video={include_video}")
        
        # Set up transcription service if needed
        transcription_service = None
        if (include_voice or include_video) and not args.skip_transcription:
            try:
                from .transcription import create_transcriber, TranscriptionService, TranscriptionCache
                
                # Create transcriber
                transcriber = create_transcriber(
                    transcriber_type=args.transcriber,
                    model_name=args.model_name
                )
                
                # Create cache if not disabled
                cache = None
                if not args.no_cache:
                    cache = TranscriptionCache(args.cache_dir)
                
                # Create service
                transcription_service = TranscriptionService(
                    transcriber=transcriber,
                    cache=cache,
                    use_cache=not args.no_cache
                )
                
                logger.info(f"Transcription service initialized with {args.transcriber} backend")
                
            except ImportError as e:
                logger.error(f"Failed to initialize transcription: {e}")
                logger.error("Install faster-whisper with: pip install faster-whisper")
                return 1
            except Exception as e:
                logger.error(f"Failed to set up transcription service: {e}")
                return 1
        
        # Process text (including transcriptions)
        logger.info("Processing text and extracting tokens...")
        exclude_words_file = args.exclude_words if args.exclude_words else None
        export_base_dir = args.input.parent if args.input.is_file() else args.input
        
        tokens = process_text(
            messages=messages,
            word_types=args.word_types,
            exclude_words_file=exclude_words_file,
            transcription_service=transcription_service,
            export_base_dir=export_base_dir,
            language_hint=args.language,
            include_text=include_text,
            include_voice=include_voice,
            include_video=include_video
        )
        
        # Analyze frequency
        logger.info("Analyzing word frequencies...")
        word_frequencies = analyze_frequency(tokens)
        
        if not word_frequencies:
            logger.warning("No words found after filtering. Try adjusting your filters.")
            return 1
        
        # Generate word cloud and save outputs
        logger.info(f"Generating word cloud and saving to {args.output}...")
        generate_wordcloud(word_frequencies, args.output)
        
        logger.info("Word cloud generation completed successfully!")
        return 0
        
    except KeyboardInterrupt:
        logger.info("Operation cancelled by user")
        return 1
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        if args.log_level == 'DEBUG':
            logger.exception("Full traceback:")
        return 1


if __name__ == '__main__':
    sys.exit(main())
