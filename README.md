# Telegram Word Cloud CLI

A powerful command-line tool for generating word clouds from Telegram chat exports. Analyze your chat history, filter by author and time periods, and create beautiful visualizations of your conversations.

## Features

- 🚀 **Efficient Processing**: Handles large Telegram export files (multi-GB) with streaming parser
- 🎯 **Smart Filtering**: Filter by author, time periods, and part-of-speech types
- 🌍 **Russian Language Support**: Advanced Russian morphological analysis with pymorphy2
- 📊 **Multiple Outputs**: Generate word clouds, frequency tables, and detailed reports
- 🎨 **Customizable**: Various word cloud themes and styles
- ⚡ **Fast**: Memory-efficient processing with progress tracking

## Installation

### Prerequisites

- Python 3.8 or higher
- Telegram export data in JSON format

### Install from Source

```bash
# Clone the repository
git clone https://github.com/nberezowsky/telegram-wordcloud-cli.git
cd telegram-wordcloud-cli

# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Install the package in development mode
pip install -e .
```

### Install as Package

```bash
# Install directly from the repository
pip install git+https://github.com/nberezowsky/telegram-wordcloud-cli.git
```

## Quick Start

### 1. Get Your Telegram Data

1. Open Telegram app
2. Go to Settings > Privacy & Security > Data Export
3. Select "Chats" and export as JSON
4. Wait for the export to complete and download the archive

### 2. Generate Your First Word Cloud

```bash
# Basic usage - analyze all your messages
tg-wordcloud -i path/to/result.json -o my_wordcloud

# Filter by author and time period
tg-wordcloud -i result.json -a "Your Name" -p 2024 -o my_2024_words

# Include adjectives and verbs, exclude custom words
tg-wordcloud -i result.json -w all -e exclude_words.txt -o comprehensive
```

## Command Line Options

```
usage: tg-wordcloud [-h] -i INPUT [-o OUTPUT] [-e EXCLUDE_WORDS] [-p PERIOD] 
                    [-a AUTHOR] [-w {nouns,adjectives,verbs,all}] 
                    [--log-level {DEBUG,INFO,WARNING,ERROR,CRITICAL}]

Generate word clouds from Telegram export data

required arguments:
  -i, --input INPUT     Path to Telegram JSON export file

optional arguments:
  -h, --help            Show this help message and exit
  -o, --output OUTPUT   Output prefix for generated files (default: output)
  -e, --exclude-words EXCLUDE_WORDS
                        Path to text file containing words to exclude (one per line)
  -p, --period PERIOD   Time period filter (examples: "2024", "2023-2024", "Jan-2024")
  -a, --author AUTHOR   Filter by author name (case-insensitive, comma-separated)
  -w, --word-types {nouns,adjectives,verbs,all}
                        Part-of-speech types to include (default: nouns)
  --log-level {DEBUG,INFO,WARNING,ERROR,CRITICAL}
                        Set logging level (default: INFO)
```

## Usage Examples

### Basic Word Cloud Generation

```bash
# Generate word cloud from all messages
tg-wordcloud -i telegram_export.json -o my_messages

# This creates:
# - my_messages.png (word cloud image)
# - my_messages.csv (frequency table)
# - my_messages.txt (detailed report)
```

### Time Period Filtering

```bash
# Analyze messages from a specific year
tg-wordcloud -i export.json -p 2024 -o messages_2024

# Analyze a date range
tg-wordcloud -i export.json -p "2023-2024" -o messages_recent

# Analyze specific month
tg-wordcloud -i export.json -p "Jan-2024" -o messages_january
tg-wordcloud -i export.json -p "2024-01" -o messages_january_alt

# Relative periods
tg-wordcloud -i export.json -p "this-year" -o messages_this_year
tg-wordcloud -i export.json -p "last-year" -o messages_last_year
```

### Author Filtering

```bash
# Filter by your messages only
tg-wordcloud -i export.json -a "Your Name" -o my_words

# Filter by multiple authors
tg-wordcloud -i export.json -a "Alice,Bob,Charlie" -o group_words
```

### Part-of-Speech Filtering

```bash
# Only nouns (default)
tg-wordcloud -i export.json -w nouns -o nouns_only

# Only adjectives
tg-wordcloud -i export.json -w adjectives -o descriptive_words

# Only verbs
tg-wordcloud -i export.json -w verbs -o action_words

# All word types
tg-wordcloud -i export.json -w all -o all_words
```

### Custom Word Exclusion

Create a file `exclude_words.txt`:
```
привет
спасибо
пожалуйста
хорошо
```

```bash
tg-wordcloud -i export.json -e exclude_words.txt -o filtered_words
```

### Advanced Examples

```bash
# Analyze your messages from 2024, include all word types, with custom exclusions
tg-wordcloud -i export.json -a "Your Name" -p 2024 -w all -e custom_stops.txt -o analysis_2024

# Debug mode for troubleshooting
tg-wordcloud -i export.json -o debug_output --log-level DEBUG

# Minimal output (only essential info)
tg-wordcloud -i export.json -o quiet_output --log-level WARNING
```

## Output Files

The tool generates multiple output files:

### Word Cloud Image (`output.png`)
- High-resolution word cloud visualization
- Automatic font selection for Russian text support
- Customizable colors and layout

### Frequency Table (`output.csv`)
- Ranked list of words with frequencies
- Includes rank, word, frequency, and percentage columns
- Perfect for further analysis in Excel or other tools

### Detailed Report (`output.txt`)
- Comprehensive statistics about your text
- Top 50 most frequent words
- Processing summary and metadata

## Time Period Formats

The tool supports various time period formats:

| Format | Example | Description |
|--------|---------|-------------|
| Year | `2024` | All messages from 2024 |
| Year Range | `2023-2024` | Messages from 2023 to 2024 |
| Month (YYYY-MM) | `2024-01` | January 2024 |
| Month (Mon-YYYY) | `Jan-2024` | January 2024 |
| Month (Full) | `January 2024` | January 2024 |
| Specific Date | `2024-01-15` | January 15, 2024 |
| Relative | `this-year` | Current year |
| Relative | `last-year` | Previous year |
| Quarter | `Q1-2024` | First quarter of 2024 |

## Performance Tips

### Large Files
- Files over 100MB automatically use streaming parser
- Memory usage stays low regardless of file size
- Processing time scales linearly with file size

### Optimization
- Use specific time periods to reduce processing time
- Filter by author early to reduce text processing load
- Use `--log-level WARNING` for faster processing (less output)

## Troubleshooting

### Common Issues

#### "No words found after filtering"
- Check if author name matches exactly (case-insensitive)
- Verify time period format
- Try broader filters (e.g., `-w all` instead of `-w nouns`)

#### "File not found" errors
- Use absolute paths for input files
- Check file permissions
- Verify JSON export is complete

#### Missing Russian characters in word cloud
- The tool automatically finds system fonts
- On Linux, install `fonts-dejavu` package
- On Windows, ensure Arial or similar fonts are available

#### Memory issues with very large files
- Streaming parser should handle files up to 10GB+
- If issues persist, try filtering by time period first
- Close other memory-intensive applications

### Debug Mode

```bash
tg-wordcloud -i export.json -o debug --log-level DEBUG
```

This provides detailed logging including:
- File parsing progress
- Filtering statistics
- Text processing details
- Error traces

## Contributing

We welcome contributions! Please see [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

### Development Setup

```bash
git clone https://github.com/nberezowsky/telegram-wordcloud-cli.git
cd telegram-wordcloud-cli
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -e .

# Run tests
pytest

# Type checking
mypy telegram_wordcloud/

# Code formatting
black telegram_wordcloud/
isort telegram_wordcloud/
```

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- [pymorphy2](https://github.com/pymorphy2/pymorphy2) for Russian morphological analysis
- [wordcloud](https://github.com/amueller/word_cloud) for word cloud generation
- [NLTK](https://www.nltk.org/) for text processing utilities
- [Telegram](https://telegram.org/) for providing data export functionality

## Support

- 📖 [Documentation](https://github.com/nberezowsky/telegram-wordcloud-cli/wiki)
- 🐛 [Issue Tracker](https://github.com/nberezowsky/telegram-wordcloud-cli/issues)
- 💬 [Discussions](https://github.com/nberezowsky/telegram-wordcloud-cli/discussions)
