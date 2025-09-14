"""
Date Period Parsing Utility

Parse various date period formats and convert them to start/end datetime tuples
for message filtering.
"""

import re
from datetime import datetime, timedelta
from typing import Tuple

from dateutil.parser import parse as dateutil_parse
from dateutil.relativedelta import relativedelta


def parse_period(period_str: str) -> Tuple[datetime, datetime]:
    """
    Parse period string and return (start_datetime, end_datetime) tuple.
    
    Supported formats:
    - Year: "2024"
    - Year range: "2024-2025", "2023-2024"
    - Month: "2024-01", "Jan-2024", "January 2024", "2024-January"
    - Day: "2024-01-15"
    - Relative: "last-year", "this-year"
    
    Args:
        period_str: String representation of the time period
        
    Returns:
        Tuple of (start_datetime, end_datetime)
        
    Raises:
        ValueError: If the period format is not recognized or invalid
    """
    period_str = period_str.strip()
    now = datetime.now()
    
    # Relative periods
    if period_str.lower() == "this-year":
        start = datetime(now.year, 1, 1)
        end = datetime(now.year, 12, 31, 23, 59, 59)
        return start, end
    
    elif period_str.lower() == "last-year":
        last_year = now.year - 1
        start = datetime(last_year, 1, 1)
        end = datetime(last_year, 12, 31, 23, 59, 59)
        return start, end
    
    # Year range: "2023-2024"
    year_range_match = re.match(r'^(\d{4})-(\d{4})$', period_str)
    if year_range_match:
        start_year = int(year_range_match.group(1))
        end_year = int(year_range_match.group(2))
        
        if start_year > end_year:
            raise ValueError(f"Start year {start_year} cannot be greater than end year {end_year}")
        
        start = datetime(start_year, 1, 1)
        end = datetime(end_year, 12, 31, 23, 59, 59)
        return start, end
    
    # Single year: "2024"
    year_match = re.match(r'^(\d{4})$', period_str)
    if year_match:
        year = int(year_match.group(1))
        start = datetime(year, 1, 1)
        end = datetime(year, 12, 31, 23, 59, 59)
        return start, end
    
    # Year-month: "2024-01"
    year_month_match = re.match(r'^(\d{4})-(\d{1,2})$', period_str)
    if year_month_match:
        year = int(year_month_match.group(1))
        month = int(year_month_match.group(2))
        
        if not 1 <= month <= 12:
            raise ValueError(f"Invalid month: {month}")
        
        start = datetime(year, month, 1)
        # Last day of the month
        if month == 12:
            end = datetime(year + 1, 1, 1) - timedelta(seconds=1)
        else:
            end = datetime(year, month + 1, 1) - timedelta(seconds=1)
        
        return start, end
    
    # Month-Year: "Jan-2024", "January-2024"
    month_year_match = re.match(r'^([a-zA-Z]+)-(\d{4})$', period_str)
    if month_year_match:
        month_str = month_year_match.group(1)
        year = int(month_year_match.group(2))
        
        try:
            # Parse month name to get month number
            temp_date = dateutil_parse(f"{month_str} 1, {year}")
            month = temp_date.month
        except ValueError:
            raise ValueError(f"Invalid month name: {month_str}")
        
        start = datetime(year, month, 1)
        # Last day of the month
        if month == 12:
            end = datetime(year + 1, 1, 1) - timedelta(seconds=1)
        else:
            end = datetime(year, month + 1, 1) - timedelta(seconds=1)
        
        return start, end
    
    # Year Month: "2024 January", "January 2024"
    try:
        # Try to parse as a general date format
        parsed_date = dateutil_parse(period_str, default=datetime(1900, 1, 1))
        
        # If only year and month are specified
        if re.match(r'.*\d{4}.*[a-zA-Z]+|[a-zA-Z]+.*\d{4}.*', period_str):
            start = datetime(parsed_date.year, parsed_date.month, 1)
            # Last day of the month
            if parsed_date.month == 12:
                end = datetime(parsed_date.year + 1, 1, 1) - timedelta(seconds=1)
            else:
                end = datetime(parsed_date.year, parsed_date.month + 1, 1) - timedelta(seconds=1)
            return start, end
        
        # If it's a specific day
        start = datetime(parsed_date.year, parsed_date.month, parsed_date.day)
        end = datetime(parsed_date.year, parsed_date.month, parsed_date.day, 23, 59, 59)
        return start, end
        
    except ValueError:
        pass
    
    # If nothing matches, try some other common patterns
    
    # Quarter patterns: "Q1-2024", "2024-Q2"
    quarter_match = re.match(r'^(?:Q(\d)-(\d{4})|(\d{4})-Q(\d))$', period_str)
    if quarter_match:
        if quarter_match.group(1):  # Q1-2024 format
            quarter = int(quarter_match.group(1))
            year = int(quarter_match.group(2))
        else:  # 2024-Q1 format
            year = int(quarter_match.group(3))
            quarter = int(quarter_match.group(4))
        
        if not 1 <= quarter <= 4:
            raise ValueError(f"Invalid quarter: {quarter}")
        
        start_month = (quarter - 1) * 3 + 1
        start = datetime(year, start_month, 1)
        
        end_month = start_month + 2
        if end_month > 12:
            end = datetime(year + 1, end_month - 12, 1) - timedelta(seconds=1)
        else:
            end = datetime(year, end_month + 1, 1) - timedelta(seconds=1)
        
        return start, end
    
    raise ValueError(
        f"Unable to parse period format: '{period_str}'. "
        f"Supported formats: '2024', '2024-2025', '2024-01', 'Jan-2024', "
        f"'January 2024', '2024-01-15', 'this-year', 'last-year', 'Q1-2024'"
    )
