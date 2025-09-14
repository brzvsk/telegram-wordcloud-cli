"""
Word Cloud Generation and Output Saving

Generate word clouds from frequency data and save outputs in multiple formats.
"""

import logging
from collections import Counter
from pathlib import Path
from typing import Dict, Optional

import matplotlib.pyplot as plt
from wordcloud import WordCloud

from lib.frequency import save_frequency_table, create_frequency_report

logger = logging.getLogger(__name__)


def find_suitable_font() -> Optional[str]:
    """
    Find a suitable font for Russian text rendering.
    
    Returns:
        Path to a suitable font file or None if none found
    """
    # Common font paths on different systems
    font_candidates = [
        # macOS
        '/System/Library/Fonts/Helvetica.ttc',
        '/Library/Fonts/Arial.ttf',
        '/System/Library/Fonts/Times.ttc',
        # Linux
        '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
        '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf',
        '/usr/share/fonts/TTF/DejaVuSans.ttf',
        # Windows (if running under WSL or Wine)
        '/mnt/c/Windows/Fonts/arial.ttf',
        'C:/Windows/Fonts/arial.ttf',
    ]
    
    for font_path in font_candidates:
        if Path(font_path).exists():
            logger.debug(f"Found suitable font: {font_path}")
            return font_path
    
    logger.warning("No suitable font found for Russian text. Word cloud may have missing characters.")
    return None


def generate_wordcloud_image(
    word_frequencies: Counter,
    output_path: Path,
    width: int = 1600,
    height: int = 800,
    background_color: str = 'white',
    colormap: str = 'viridis',
    max_words: int = 1000
) -> None:
    """
    Generate and save word cloud image.
    
    Args:
        word_frequencies: Counter with word frequencies
        output_path: Path where to save the word cloud image
        width: Width of the image in pixels
        height: Height of the image in pixels
        background_color: Background color of the word cloud
        colormap: Matplotlib colormap to use
        max_words: Maximum number of words to include
    """
    logger.info(f"Generating word cloud image: {output_path}")
    
    # Find suitable font for Russian text
    font_path = find_suitable_font()
    
    # Convert Counter to dict for WordCloud
    frequencies = dict(word_frequencies.most_common(max_words))
    
    if not frequencies:
        logger.error("No word frequencies provided for word cloud generation")
        return
    
    # Create WordCloud instance
    wordcloud_kwargs = {
        'width': width,
        'height': height,
        'background_color': background_color,
        'colormap': colormap,
        'max_words': max_words,
        'relative_scaling': 0.5,
        'min_font_size': 10,
        'collocations': False,  # Avoid pairing words together
    }
    
    # Add font path if found
    if font_path:
        wordcloud_kwargs['font_path'] = font_path
    
    try:
        # Generate word cloud
        wc = WordCloud(**wordcloud_kwargs)
        wc.generate_from_frequencies(frequencies)
        
        # Create matplotlib figure
        plt.figure(figsize=(20, 10), facecolor=background_color.lower())
        plt.imshow(wc, interpolation='bilinear')
        plt.axis('off')
        plt.tight_layout(pad=0)
        
        # Ensure output directory exists
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Save the image
        plt.savefig(
            output_path, 
            bbox_inches='tight', 
            facecolor=background_color.lower(),
            dpi=150
        )
        plt.close()
        
        logger.info(f"Word cloud image saved successfully: {output_path}")
        
    except Exception as e:
        logger.error(f"Error generating word cloud: {e}")
        raise


def generate_wordcloud(
    word_frequencies: Counter, 
    output_prefix: str,
    save_formats: tuple = ('png', 'csv', 'txt')
) -> None:
    """
    Generate word cloud and save all output formats.
    
    Args:
        word_frequencies: Counter with word frequencies
        output_prefix: Prefix for output file names (without extension)
        save_formats: Tuple of formats to save ('png', 'csv', 'txt')
    """
    logger.info(f"Generating outputs with prefix: {output_prefix}")
    
    if not word_frequencies:
        logger.error("No word frequencies provided")
        return
    
    # Create output path
    output_path = Path(output_prefix).resolve()
    
    # Generate word cloud image if requested
    if 'png' in save_formats:
        image_path = output_path.with_suffix('.png')
        generate_wordcloud_image(word_frequencies, image_path)
    
    # Save frequency table if requested
    if 'csv' in save_formats:
        csv_path = output_path.with_suffix('.csv')
        save_frequency_table(word_frequencies, csv_path)
    
    # Generate detailed report if requested
    if 'txt' in save_formats:
        report_path = output_path.with_suffix('.txt')
        create_frequency_report(word_frequencies, report_path)
    
    logger.info("All output files generated successfully")


def generate_themed_wordclouds(
    word_frequencies: Counter,
    output_prefix: str,
    themes: Optional[Dict[str, Dict]] = None
) -> None:
    """
    Generate multiple word clouds with different themes/styles.
    
    Args:
        word_frequencies: Counter with word frequencies
        output_prefix: Base prefix for output file names
        themes: Dictionary of theme configurations
    """
    if themes is None:
        themes = {
            'dark': {
                'background_color': 'black',
                'colormap': 'plasma',
                'suffix': '_dark'
            },
            'light': {
                'background_color': 'white',
                'colormap': 'viridis',
                'suffix': '_light'
            },
            'blue': {
                'background_color': 'navy',
                'colormap': 'Blues',
                'suffix': '_blue'
            }
        }
    
    output_path = Path(output_prefix).resolve()
    
    for theme_name, theme_config in themes.items():
        logger.info(f"Generating {theme_name} themed word cloud")
        
        suffix = theme_config.get('suffix', f'_{theme_name}')
        themed_path = output_path.with_stem(output_path.stem + suffix)
        
        # Extract theme parameters
        background_color = theme_config.get('background_color', 'white')
        colormap = theme_config.get('colormap', 'viridis')
        
        generate_wordcloud_image(
            word_frequencies,
            themed_path.with_suffix('.png'),
            background_color=background_color,
            colormap=colormap
        )


def create_comparison_wordcloud(
    frequencies_dict: Dict[str, Counter],
    output_prefix: str
) -> None:
    """
    Create side-by-side comparison of multiple word frequency sets.
    
    Args:
        frequencies_dict: Dictionary mapping labels to Counter objects
        output_prefix: Prefix for output file names
    """
    if len(frequencies_dict) < 2:
        logger.error("Need at least 2 frequency sets for comparison")
        return
    
    logger.info(f"Creating comparison word cloud for {len(frequencies_dict)} sets")
    
    output_path = Path(output_prefix).resolve()
    
    # Create subplots
    fig, axes = plt.subplots(1, len(frequencies_dict), figsize=(20, 8))
    if len(frequencies_dict) == 2:
        axes = [axes[0], axes[1]]  # Ensure axes is always a list
    
    font_path = find_suitable_font()
    
    for i, (label, frequencies) in enumerate(frequencies_dict.items()):
        if not frequencies:
            logger.warning(f"Empty frequencies for {label}")
            continue
        
        # Generate individual word cloud
        wordcloud_kwargs = {
            'width': 800,
            'height': 400,
            'background_color': 'white',
            'colormap': f'Set{i+1}',
            'max_words': 500,
        }
        
        if font_path:
            wordcloud_kwargs['font_path'] = font_path
        
        wc = WordCloud(**wordcloud_kwargs)
        wc.generate_from_frequencies(dict(frequencies.most_common(500)))
        
        # Plot on subplot
        axes[i].imshow(wc, interpolation='bilinear')
        axes[i].set_title(label, fontsize=16, fontweight='bold')
        axes[i].axis('off')
    
    plt.tight_layout()
    
    # Ensure output directory exists
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Save comparison image
    comparison_path = output_path.with_stem(output_path.stem + '_comparison')
    plt.savefig(comparison_path.with_suffix('.png'), bbox_inches='tight', dpi=150)
    plt.close()
    
    logger.info(f"Comparison word cloud saved: {comparison_path.with_suffix('.png')}")
