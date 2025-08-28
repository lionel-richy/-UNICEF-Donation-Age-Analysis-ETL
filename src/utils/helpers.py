"""
Helper utilities for data processing and validation.

This module provides common utility functions used across the ETL pipeline.
"""

import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import pandas as pd
from pydantic import ValidationError

from src.utils.logger import get_logger

logger = get_logger(__name__)


def validate_postal_code(postal_code: str) -> bool:
    """
    Validate German postal code format.
    
    Args:
        postal_code: Postal code string to validate
        
    Returns:
        bool: True if valid, False otherwise
    """
    if not postal_code or not isinstance(postal_code, str):
        return False
    
    # German postal codes are 5 digits
    pattern = r'^\d{5}$'
    return bool(re.match(pattern, postal_code.strip()))


def validate_kgs(kgs: str) -> bool:
    """
    Validate Kreisgemeindeschlüssel (KGS) format.
    
    Args:
        kgs: KGS string to validate
        
    Returns:
        bool: True if valid, False otherwise
    """
    if not kgs or not isinstance(kgs, str):
        return False
    
    # KGS is typically 8 digits (2 for state, 2 for district, 4 for municipality)
    pattern = r'^\d{8}$'
    return bool(re.match(pattern, kgs.strip()))


def standardize_kgs(kgs: str) -> str:
    """
    Standardize KGS format by ensuring it's 8 digits with leading zeros.
    
    Args:
        kgs: KGS string to standardize
        
    Returns:
        str: Standardized KGS string
    """
    if not kgs:
        return ""
    
    # Remove any non-digit characters
    digits_only = re.sub(r'\D', '', str(kgs))
    
    # Pad with leading zeros to ensure 8 digits
    return digits_only.zfill(8)


def extract_age_group(age: int) -> str:
    """
    Categorize age into age groups for analysis.
    
    Args:
        age: Age in years
        
    Returns:
        str: Age group category
    """
    if age < 18:
        return "Under 18"
    elif age < 25:
        return "18-24"
    elif age < 35:
        return "25-34"
    elif age < 45:
        return "35-44"
    elif age < 55:
        return "45-54"
    elif age < 65:
        return "55-64"
    elif age < 75:
        return "65-74"
    else:
        return "75+"


def calculate_donation_statistics(df: pd.DataFrame, amount_column: str) -> Dict[str, Any]:
    """
    Calculate comprehensive donation statistics.
    
    Args:
        df: DataFrame containing donation data
        amount_column: Name of the column containing donation amounts
        
    Returns:
        Dict[str, Any]: Dictionary containing various statistics
    """
    if df.empty:
        return {
            "total_donations": 0,
            "total_amount": 0.0,
            "average_amount": 0.0,
            "median_amount": 0.0,
            "min_amount": 0.0,
            "max_amount": 0.0,
            "std_amount": 0.0,
        }
    
    amounts = df[amount_column].dropna()
    
    return {
        "total_donations": len(amounts),
        "total_amount": amounts.sum(),
        "average_amount": amounts.mean(),
        "median_amount": amounts.median(),
        "min_amount": amounts.min(),
        "max_amount": amounts.max(),
        "std_amount": amounts.std(),
    }


def validate_dataframe_schema(
    df: pd.DataFrame, 
    required_columns: List[str], 
    optional_columns: Optional[List[str]] = None
) -> bool:
    """
    Validate DataFrame schema against required and optional columns.
    
    Args:
        df: DataFrame to validate
        required_columns: List of required column names
        optional_columns: List of optional column names
        
    Returns:
        bool: True if schema is valid, False otherwise
    """
    if df is None or df.empty:
        logger.warning("DataFrame is None or empty")
        return False
    
    df_columns = set(df.columns)
    required_set = set(required_columns)
    
    # Check required columns
    missing_required = required_set - df_columns
    if missing_required:
        logger.error(f"Missing required columns: {missing_required}")
        return False
    
    # Check optional columns if provided
    if optional_columns:
        optional_set = set(optional_columns)
        unexpected_columns = df_columns - required_set - optional_set
        if unexpected_columns:
            logger.warning(f"Unexpected columns found: {unexpected_columns}")
    
    logger.info(f"DataFrame schema validation passed. Shape: {df.shape}")
    return True


def safe_numeric_conversion(
    value: Any, 
    default: Union[int, float] = 0
) -> Union[int, float]:
    """
    Safely convert value to numeric type.
    
    Args:
        value: Value to convert
        default: Default value if conversion fails
        
    Returns:
        Union[int, float]: Converted numeric value
    """
    if pd.isna(value) or value is None:
        return default
    
    try:
        if isinstance(value, (int, float)):
            return value
        elif isinstance(value, str):
            # Remove common non-numeric characters
            cleaned = re.sub(r'[^\d.-]', '', value.strip())
            if cleaned:
                return float(cleaned)
        return default
    except (ValueError, TypeError):
        return default


def create_output_filename(
    prefix: str, 
    suffix: str = "", 
    extension: str = "csv"
) -> str:
    """
    Create standardized output filename with timestamp.
    
    Args:
        prefix: Filename prefix
        suffix: Optional suffix
        extension: File extension
        
    Returns:
        str: Generated filename
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    parts = [prefix, timestamp]
    if suffix:
        parts.append(suffix)
    
    return f"{'_'.join(parts)}.{extension}"


def ensure_directory(path: Union[str, Path]) -> Path:
    """
    Ensure directory exists, create if necessary.
    
    Args:
        path: Directory path
        
    Returns:
        Path: Path object for the directory
    """
    path_obj = Path(path)
    path_obj.mkdir(parents=True, exist_ok=True)
    return path_obj


def format_currency(amount: float, currency: str = "EUR") -> str:
    """
    Format amount as currency string.
    
    Args:
        amount: Amount to format
        currency: Currency code
        
    Returns:
        str: Formatted currency string
    """
    if currency == "EUR":
        return f"€{amount:,.2f}"
    else:
        return f"{currency} {amount:,.2f}"


def calculate_percentage_change(old_value: float, new_value: float) -> float:
    """
    Calculate percentage change between two values.
    
    Args:
        old_value: Original value
        new_value: New value
        
    Returns:
        float: Percentage change
    """
    if old_value == 0:
        return 0.0 if new_value == 0 else float('inf')
    
    return ((new_value - old_value) / old_value) * 100


def retry_on_exception(
    max_retries: int = 3, 
    delay: float = 1.0, 
    backoff: float = 2.0
):
    """
    Decorator to retry function on exception.
    
    Args:
        max_retries: Maximum number of retry attempts
        delay: Initial delay between retries in seconds
        backoff: Multiplier for delay on each retry
        
    Returns:
        Callable: Decorated function
    """
    def decorator(func):
        def wrapper(*args, **kwargs):
            last_exception = None
            current_delay = delay
            
            for attempt in range(max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    if attempt < max_retries:
                        logger.warning(
                            f"Attempt {attempt + 1} failed: {e}. "
                            f"Retrying in {current_delay} seconds..."
                        )
                        import time
                        time.sleep(current_delay)
                        current_delay *= backoff
                    else:
                        logger.error(f"All {max_retries + 1} attempts failed")
            
            raise last_exception
        
        return wrapper
    return decorator
