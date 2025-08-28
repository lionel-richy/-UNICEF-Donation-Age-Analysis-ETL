"""
CSV extractor for postal code mapping data.

This module handles data extraction from local CSV files,
specifically the postal code to KGS mapping file.
"""

import csv
from pathlib import Path
from typing import Dict, List, Optional

import pandas as pd

from config.settings import get_settings
from src.utils.logger import LoggerMixin, get_logger
from src.utils.helpers import validate_dataframe_schema, validate_postal_code, validate_kgs

logger = get_logger(__name__)


class CSVExtractor(LoggerMixin):
    """
    Extractor for CSV files, specifically postal code mapping data.
    
    This class handles the loading and validation of CSV files,
    with special focus on the postal code to KGS mapping file.
    """
    
    def __init__(self, data_dir: Optional[Path] = None):
        """
        Initialize the CSV extractor.
        
        Args:
            data_dir: Directory containing CSV files
        """
        self.settings = get_settings()
        self.data_dir = data_dir or self.settings.data_dir
        
        if not self.data_dir.exists():
            self.logger.warning(f"Data directory does not exist: {self.data_dir}")
            self.data_dir.mkdir(parents=True, exist_ok=True)
        
        self.logger.info(f"Initialized CSV extractor with data directory: {self.data_dir}")
    
    def extract_postal_code_mapping(self, filename: Optional[str] = None) -> pd.DataFrame:
        """
        Extract postal code to KGS mapping data.
        
        Args:
            filename: Name of the CSV file (default: from settings)
            
        Returns:
            pd.DataFrame: Postal code mapping data
        """
        filename = filename or self.settings.postal_code_mapping_file
        file_path = self.data_dir / filename
        
        self.logger.info(f"Extracting postal code mapping from: {file_path}")
        
        if not file_path.exists():
            raise FileNotFoundError(
                f"Postal code mapping file not found: {file_path}. "
                "Please ensure the file exists in the data directory."
            )
        
        try:
            # Load the CSV file
            df = self._load_csv_file(file_path)
            
            # Validate schema
            required_columns = ['postal_code', 'kgs', 'region_name']
            
            if not validate_dataframe_schema(df, required_columns):
                raise ValueError("Postal code mapping schema validation failed")
            
            # Clean and validate the data
            df = self._clean_postal_code_mapping(df)
            
            self.logger.info(f"Successfully extracted postal code mapping: {len(df)} records")
            return df
            
        except Exception as e:
            self.logger.error(f"Failed to extract postal code mapping: {e}")
            raise
    
    def extract_generic_csv(self, filename: str, **kwargs) -> pd.DataFrame:
        """
        Extract data from any CSV file.
        
        Args:
            filename: Name of the CSV file
            **kwargs: Additional arguments to pass to pd.read_csv
            
        Returns:
            pd.DataFrame: Loaded CSV data
        """
        file_path = self.data_dir / filename
        
        self.logger.info(f"Extracting generic CSV data from: {file_path}")
        
        if not file_path.exists():
            raise FileNotFoundError(f"CSV file not found: {file_path}")
        
        try:
            # Load the CSV file with provided arguments
            df = self._load_csv_file(file_path, **kwargs)
            
            self.logger.info(f"Successfully extracted CSV data: {len(df)} records")
            return df
            
        except Exception as e:
            self.logger.error(f"Failed to extract CSV data: {e}")
            raise
    
    def _load_csv_file(self, file_path: Path, **kwargs) -> pd.DataFrame:
        """
        Load a CSV file with error handling and encoding detection.
        
        Args:
            file_path: Path to the CSV file
            **kwargs: Additional arguments to pass to pd.read_csv
            
        Returns:
            pd.DataFrame: Loaded CSV data
        """
        # Try different encodings
        encodings = ['utf-8', 'latin-1', 'cp1252', 'iso-8859-1']
        
        for encoding in encodings:
            try:
                # Default parameters for CSV reading
                default_params = {
                    'encoding': encoding,
                    'delimiter': ',',
                    'quotechar': '"',
                    'escapechar': '\\',
                    'low_memory': False,
                    'on_bad_lines': 'warn'
                }
                
                # Update with any provided kwargs
                default_params.update(kwargs)
                
                df = pd.read_csv(file_path, **default_params)
                
                self.logger.info(f"Successfully loaded CSV with encoding: {encoding}")
                return df
                
            except UnicodeDecodeError:
                self.logger.debug(f"Failed to decode with encoding: {encoding}")
                continue
            except Exception as e:
                self.logger.warning(f"Error loading CSV with encoding {encoding}: {e}")
                continue
        
        raise ValueError(f"Failed to load CSV file with any encoding: {file_path}")
    
    def _clean_postal_code_mapping(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Clean and validate postal code mapping data.
        
        Args:
            df: Raw postal code mapping DataFrame
            
        Returns:
            pd.DataFrame: Cleaned postal code mapping DataFrame
        """
        df_clean = df.copy()
        
        # Clean postal codes
        if 'postal_code' in df_clean.columns:
            df_clean['postal_code'] = df_clean['postal_code'].astype(str).str.strip()
            
            # Validate postal codes
            valid_postal_codes = df_clean['postal_code'].apply(validate_postal_code)
            invalid_count = (~valid_postal_codes).sum()
            
            if invalid_count > 0:
                self.logger.warning(f"Found {invalid_count} invalid postal codes")
                df_clean = df_clean[valid_postal_codes]
        
        # Clean KGS codes
        if 'kgs' in df_clean.columns:
            df_clean['kgs'] = df_clean['kgs'].astype(str).str.strip()
            
            # Validate KGS codes
            valid_kgs = df_clean['kgs'].apply(validate_kgs)
            invalid_count = (~valid_kgs).sum()
            
            if invalid_count > 0:
                self.logger.warning(f"Found {invalid_count} invalid KGS codes")
                df_clean = df_clean[valid_kgs]
        
        # Clean region names
        if 'region_name' in df_clean.columns:
            df_clean['region_name'] = df_clean['region_name'].astype(str).str.strip()
        
        # Remove duplicates
        initial_count = len(df_clean)
        df_clean = df_clean.drop_duplicates()
        
        if len(df_clean) < initial_count:
            self.logger.info(f"Removed {initial_count - len(df_clean)} duplicate records")
        
        # Remove rows with missing critical data
        critical_columns = ['postal_code', 'kgs']
        initial_count = len(df_clean)
        df_clean = df_clean.dropna(subset=critical_columns)
        
        if len(df_clean) < initial_count:
            self.logger.warning(
                f"Removed {initial_count - len(df_clean)} rows with missing critical data"
            )
        
        return df_clean
    
    def get_available_files(self) -> List[str]:
        """
        Get list of available CSV files in the data directory.
        
        Returns:
            List[str]: List of CSV file names
        """
        try:
            csv_files = list(self.data_dir.glob("*.csv"))
            return [f.name for f in csv_files]
        except Exception as e:
            self.logger.error(f"Failed to get available files: {e}")
            return []
    
    def validate_csv_structure(self, filename: str) -> Dict[str, any]:
        """
        Validate the structure of a CSV file.
        
        Args:
            filename: Name of the CSV file to validate
            
        Returns:
            Dict[str, any]: Validation results
        """
        file_path = self.data_dir / filename
        
        if not file_path.exists():
            return {
                'valid': False,
                'error': f"File not found: {file_path}"
            }
        
        try:
            # Try to load the file
            df = self._load_csv_file(file_path)
            
            # Basic validation
            validation_result = {
                'valid': True,
                'file_path': str(file_path),
                'rows': len(df),
                'columns': len(df.columns),
                'column_names': list(df.columns),
                'file_size_mb': file_path.stat().st_size / (1024 * 1024),
                'missing_values': df.isnull().sum().to_dict()
            }
            
            return validation_result
            
        except Exception as e:
            return {
                'valid': False,
                'error': str(e),
                'file_path': str(file_path)
            }
    
    def create_sample_postal_code_mapping(self) -> pd.DataFrame:
        """
        Create a sample postal code mapping file for testing purposes.
        
        Returns:
            pd.DataFrame: Sample postal code mapping data
        """
        self.logger.info("Creating sample postal code mapping data")
        
        # Sample data for German postal codes and KGS
        sample_data = [
            {'postal_code': '10115', 'kgs': '11000000', 'region_name': 'Berlin-Mitte'},
            {'postal_code': '10117', 'kgs': '11000000', 'region_name': 'Berlin-Mitte'},
            {'postal_code': '10119', 'kgs': '11000000', 'region_name': 'Berlin-Mitte'},
            {'postal_code': '20095', 'kgs': '02000000', 'region_name': 'Hamburg-Mitte'},
            {'postal_code': '20097', 'kgs': '02000000', 'region_name': 'Hamburg-Mitte'},
            {'postal_code': '20099', 'kgs': '02000000', 'region_name': 'Hamburg-Mitte'},
            {'postal_code': '80331', 'kgs': '09162000', 'region_name': 'München'},
            {'postal_code': '80335', 'kgs': '09162000', 'region_name': 'München'},
            {'postal_code': '80336', 'kgs': '09162000', 'region_name': 'München'},
            {'postal_code': '50667', 'kgs': '05315000', 'region_name': 'Köln'},
            {'postal_code': '50668', 'kgs': '05315000', 'region_name': 'Köln'},
            {'postal_code': '50670', 'kgs': '05315000', 'region_name': 'Köln'},
        ]
        
        df = pd.DataFrame(sample_data)
        
        # Save to file
        output_path = self.data_dir / self.settings.postal_code_mapping_file
        df.to_csv(output_path, index=False)
        
        self.logger.info(f"Created sample postal code mapping file: {output_path}")
        return df
    
    def extract(self, filename: Optional[str] = None) -> pd.DataFrame:
        """
        Extract postal code mapping data (alias for extract_postal_code_mapping).
        
        Args:
            filename: Name of the CSV file (default: from settings)
            
        Returns:
            pd.DataFrame: Postal code mapping data
        """
        return self.extract_postal_code_mapping(filename)
