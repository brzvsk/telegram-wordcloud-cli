#!/usr/bin/env python3
"""
Telegram Word Cloud Generator - Main Entry Point

This script provides an alternative way to run the CLI by directly executing main.py.
The preferred method is to use the installed 'tg-wordcloud' command.
"""

import sys

from telegram_wordcloud_cli.cli import main


if __name__ == '__main__':
    sys.exit(main())
