"""
Word Frequency Analysis

Analyze token frequencies and export results to various formats.
"""

import logging
from collections import Counter
from pathlib import Path
from typing import Dict, Generator, List, Tuple

import pandas as pd

logger = logging.getLogger(__name__)


def analyze_frequency(tokens: Generator[str, None, None]) -> Counter:
    """
    Analyze frequency of tokens and return a Counter object.
    
    Args:
        tokens: Generator yielding normalized tokens
        
    Returns:
        Counter object with word frequencies
    """
    logger.info("Analyzing word frequencies...")
    
    counter = Counter()
    token_count = 0
    
    for token in tokens:
        counter[token] += 1
        token_count += 1
        
        # Log progress every 10,000 tokens
        if token_count % 10000 == 0:
            logger.debug(f"Processed {token_count} tokens, unique words: {len(counter)}")
    
    logger.info(f"Frequency analysis completed: {len(counter)} unique words from {token_count} total tokens")
    
    return counter


def top_n(counter: Counter, n: int = 1000) -> List[Tuple[str, int]]:
    """
    Get top N most frequent words.
    
    Args:
        counter: Word frequency counter
        n: Number of top words to return
        
    Returns:
        List of (word, frequency) tuples sorted by frequency (descending)
    """
    return counter.most_common(n)


def save_frequency_table(
    counter: Counter, 
    output_path: Path, 
    top_n_words: int = None
) -> None:
    """
    Save frequency table to CSV file.
    
    Args:
        counter: Word frequency counter
        output_path: Path for the output CSV file
        top_n_words: Optional limit to top N words (saves all if None)
    """
    logger.info(f"Saving frequency table to {output_path}")
    
    # Get word frequency data
    if top_n_words:
        word_freq_data = counter.most_common(top_n_words)
        logger.info(f"Saving top {top_n_words} words")
    else:
        word_freq_data = counter.most_common()
        logger.info(f"Saving all {len(counter)} words")
    
    # Create DataFrame
    df = pd.DataFrame(word_freq_data, columns=['word', 'frequency'])
    
    # Add additional statistics
    df['rank'] = range(1, len(df) + 1)
    df['percentage'] = (df['frequency'] / df['frequency'].sum() * 100).round(2)
    
    # Reorder columns
    df = df[['rank', 'word', 'frequency', 'percentage']]
    
    # Ensure output directory exists
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Save to CSV
    df.to_csv(output_path, index=False, encoding='utf-8')
    logger.info(f"Frequency table saved successfully to {output_path}")


def get_frequency_stats(counter: Counter) -> Dict[str, int]:
    """
    Get basic statistics about the word frequencies.
    
    Args:
        counter: Word frequency counter
        
    Returns:
        Dictionary with frequency statistics
    """
    if not counter:
        return {
            'unique_words': 0,
            'total_tokens': 0,
            'max_frequency': 0,
            'min_frequency': 0,
            'words_appearing_once': 0
        }
    
    frequencies = list(counter.values())
    
    return {
        'unique_words': len(counter),
        'total_tokens': sum(frequencies),
        'max_frequency': max(frequencies),
        'min_frequency': min(frequencies),
        'words_appearing_once': sum(1 for freq in frequencies if freq == 1)
    }


def filter_frequency_threshold(
    counter: Counter, 
    min_frequency: int = 2
) -> Counter:
    """
    Filter words below a minimum frequency threshold.
    
    Args:
        counter: Original word frequency counter
        min_frequency: Minimum frequency threshold
        
    Returns:
        New counter with words filtered by minimum frequency
    """
    filtered_counter = Counter()
    
    for word, frequency in counter.items():
        if frequency >= min_frequency:
            filtered_counter[word] = frequency
    
    logger.info(f"Frequency filtering: {len(filtered_counter)}/{len(counter)} words kept (min_freq={min_frequency})")
    
    return filtered_counter


def merge_frequencies(*counters: Counter) -> Counter:
    """
    Merge multiple frequency counters.
    
    Args:
        *counters: Multiple Counter objects to merge
        
    Returns:
        Single Counter with merged frequencies
    """
    merged = Counter()
    
    for counter in counters:
        merged.update(counter)
    
    return merged


def create_frequency_report(counter: Counter, output_path: Path) -> None:
    """
    Create a detailed frequency analysis report.
    
    Args:
        counter: Word frequency counter
        output_path: Path for the output text report
    """
    stats = get_frequency_stats(counter)
    top_words = top_n(counter, 50)
    
    # Ensure output directory exists
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write("=== TELEGRAM WORD CLOUD FREQUENCY REPORT ===\n\n")
        
        f.write("STATISTICS:\n")
        f.write(f"  Unique words: {stats['unique_words']:,}\n")
        f.write(f"  Total tokens: {stats['total_tokens']:,}\n")
        f.write(f"  Most frequent word appears: {stats['max_frequency']:,} times\n")
        f.write(f"  Least frequent word appears: {stats['min_frequency']:,} times\n")
        f.write(f"  Words appearing only once: {stats['words_appearing_once']:,}\n")
        
        f.write(f"\nTOP 50 MOST FREQUENT WORDS:\n")
        f.write("-" * 40 + "\n")
        f.write(f"{'Rank':<6} {'Word':<20} {'Frequency':<12} {'Percentage'}\n")
        f.write("-" * 40 + "\n")
        
        total_tokens = stats['total_tokens']
        for i, (word, freq) in enumerate(top_words, 1):
            percentage = (freq / total_tokens * 100) if total_tokens > 0 else 0
            f.write(f"{i:<6} {word:<20} {freq:<12,} {percentage:.2f}%\n")
    
    logger.info(f"Frequency report saved to {output_path}")
