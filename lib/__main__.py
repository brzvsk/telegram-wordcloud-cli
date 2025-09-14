#!/usr/bin/env python3
"""
Main entry point for running the lib module as a script.
"""

from .cli import main

if __name__ == '__main__':
    import sys
    sys.exit(main())
