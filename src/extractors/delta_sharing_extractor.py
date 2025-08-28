"""
Delta Sharing extractor for UNICEF donation data.

This module handles data extraction from UNICEF's Databricks database
using the Delta Sharing protocol.
"""

import os
from pathlib import Path
from typing import Dict, List, Optional

import pandas as pd
from delta_sharing import DataSharingClient, Table

from config.settings import get_settings
from src.utils.logger import LoggerMixin, get_logger
from src.utils.helpers import retry_on_exception, validate_dataframe_schema

logger = get_logger(__name__)


class DeltaSharingExtractor(LoggerMixin):
    """
    Extractor for UNICEF donation data using Delta Sharing protocol.
    
    This class handles the connection to UNICEF's Databricks database
    and extracts transactional donation data.
    """
    
    def __init__(self, profile_path: Optional[str] = None):
        """
        Initialize the Delta Sharing extractor.
        
        Args:
            profile_path: Path to Delta Sharing profile file
        """
        self.settings = get_settings()
        self.profile_path = profile_path or self.settings.delta_sharing_profile_path
        
        if not self.profile_path or not Path(self.profile_path).exists():
            raise FileNotFoundError(
                f"Delta Sharing profile file not found: {self.profile_path}. "
                "Please contact markus.franke@unicef.de or markus.backes@unicef.de "
                "to obtain your profile file."
            )
        
        self.client = None
        self.logger.info(f"Initialized Delta Sharing extractor with profile: {self.profile_path}")
    
    def _initialize_client(self) -> DataSharingClient:
        """
        Initialize the Delta Sharing client.
        
        Returns:
            DataSharingClient: Configured client instance
        """
        if self.client is None:
            try:
                self.client = DataSharingClient.reader(self.profile_path)
                self.logger.info("Delta Sharing client initialized successfully")
            except Exception as e:
                self.logger.error(f"Failed to initialize Delta Sharing client: {e}")
                raise
        
        return self.client
    
    @retry_on_exception(max_retries=3, delay=2.0)
    def _load_table(self, table_name: str, limit: Optional[int] = None) -> pd.DataFrame:
        """
        Load data from a specific table.
        
        Args:
            table_name: Name of the table to load
            limit: Optional limit on number of rows to load
            
        Returns:
            pd.DataFrame: Loaded data
        """
        client = self._initialize_client()
        
        try:
            # Load the table
            table = Table(name=table_name, share="unicef_share", schema="donations")
            
            if limit:
                df = client.to_pandas(table, limit=limit)
            else:
                df = client.to_pandas(table)
            
            self.logger.info(f"Successfully loaded table {table_name} with {len(df)} rows")
            return df
            
        except Exception as e:
            self.logger.error(f"Failed to load table {table_name}: {e}")
            raise
    
    def extract_donations(self, limit: Optional[int] = None) -> pd.DataFrame:
        """
        Extract donation transaction data.
        
        Args:
            limit: Optional limit on number of rows to extract
            
        Returns:
            pd.DataFrame: Donation transaction data
        """
        self.logger.info("Starting donation data extraction")
        
        try:
            # Load donation transactions table
            df = self._load_table("donation_transactions", limit=limit)
            
            # Validate schema
            required_columns = [
                "transaction_id", "donor_id", "amount", "currency", 
                "transaction_date", "postal_code", "donation_type"
            ]
            
            if not validate_dataframe_schema(df, required_columns):
                raise ValueError("Donation data schema validation failed")
            
            # Basic data cleaning
            df = self._clean_donation_data(df)
            
            self.logger.info(f"Successfully extracted {len(df)} donation records")
            return df
            
        except Exception as e:
            self.logger.error(f"Failed to extract donation data: {e}")
            raise
    
    def extract_donor_profiles(self, limit: Optional[int] = None) -> pd.DataFrame:
        """
        Extract donor profile data.
        
        Args:
            limit: Optional limit on number of rows to extract
            
        Returns:
            pd.DataFrame: Donor profile data
        """
        self.logger.info("Starting donor profile extraction")
        
        try:
            # Load donor profiles table
            df = self._load_table("donor_profiles", limit=limit)
            
            # Validate schema
            required_columns = [
                "donor_id", "age", "gender", "postal_code", 
                "registration_date", "donor_segment"
            ]
            
            if not validate_dataframe_schema(df, required_columns):
                raise ValueError("Donor profile data schema validation failed")
            
            # Basic data cleaning
            df = self._clean_donor_data(df)
            
            self.logger.info(f"Successfully extracted {len(df)} donor profiles")
            return df
            
        except Exception as e:
            self.logger.error(f"Failed to extract donor profile data: {e}")
            raise
    
    def extract(self, limit: Optional[int] = None) -> Dict[str, pd.DataFrame]:
        """
        Extract all available donation-related data.
        
        Args:
            limit: Optional limit on number of rows to extract per table
            
        Returns:
            Dict[str, pd.DataFrame]: Dictionary containing extracted datasets
        """
        self.logger.info("Starting comprehensive data extraction")
        
        try:
            results = {}
            
            # Extract donation transactions
            results['donations'] = self.extract_donations(limit)
            
            # Extract donor profiles
            results['donors'] = self.extract_donor_profiles(limit)
            
            # Log summary statistics
            for dataset_name, df in results.items():
                self.logger.info(f"{dataset_name}: {len(df)} records, {len(df.columns)} columns")
            
            return results
            
        except Exception as e:
            self.logger.error(f"Failed to extract data: {e}")
            raise
    
    def _clean_donation_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Clean and validate donation data.
        
        Args:
            df: Raw donation DataFrame
            
        Returns:
            pd.DataFrame: Cleaned donation DataFrame
        """
        # Create a copy to avoid modifying original
        df_clean = df.copy()
        
        # Convert date columns
        if 'transaction_date' in df_clean.columns:
            df_clean['transaction_date'] = pd.to_datetime(
                df_clean['transaction_date'], errors='coerce'
            )
        
        # Ensure amount is numeric
        if 'amount' in df_clean.columns:
            df_clean['amount'] = pd.to_numeric(df_clean['amount'], errors='coerce')
        
        # Clean postal codes
        if 'postal_code' in df_clean.columns:
            df_clean['postal_code'] = df_clean['postal_code'].astype(str).str.strip()
        
        # Remove rows with missing critical data
        critical_columns = ['transaction_id', 'amount', 'postal_code']
        initial_count = len(df_clean)
        df_clean = df_clean.dropna(subset=critical_columns)
        
        if len(df_clean) < initial_count:
            self.logger.warning(
                f"Removed {initial_count - len(df_clean)} rows with missing critical data"
            )
        
        return df_clean
    
    def _clean_donor_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Clean and validate donor data.
        
        Args:
            df: Raw donor DataFrame
            
        Returns:
            pd.DataFrame: Cleaned donor DataFrame
        """
        # Create a copy to avoid modifying original
        df_clean = df.copy()
        
        # Convert date columns
        if 'registration_date' in df_clean.columns:
            df_clean['registration_date'] = pd.to_datetime(
                df_clean['registration_date'], errors='coerce'
            )
        
        # Ensure age is numeric and reasonable
        if 'age' in df_clean.columns:
            df_clean['age'] = pd.to_numeric(df_clean['age'], errors='coerce')
            # Filter out unreasonable ages
            df_clean = df_clean[
                (df_clean['age'] >= 0) & (df_clean['age'] <= 120)
            ]
        
        # Clean postal codes
        if 'postal_code' in df_clean.columns:
            df_clean['postal_code'] = df_clean['postal_code'].astype(str).str.strip()
        
        # Remove rows with missing critical data
        critical_columns = ['donor_id', 'age', 'postal_code']
        initial_count = len(df_clean)
        df_clean = df_clean.dropna(subset=critical_columns)
        
        if len(df_clean) < initial_count:
            self.logger.warning(
                f"Removed {initial_count - len(df_clean)} rows with missing critical data"
            )
        
        return df_clean
    
    def get_table_info(self) -> Dict[str, Dict]:
        """
        Get information about available tables.
        
        Returns:
            Dict[str, Dict]: Table information
        """
        try:
            client = self._initialize_client()
            
            # This would need to be implemented based on the actual Delta Sharing API
            # For now, return basic information
            return {
                "donation_transactions": {
                    "description": "Transactional donation data",
                    "estimated_rows": "Variable",
                    "last_updated": "Unknown"
                },
                "donor_profiles": {
                    "description": "Donor demographic and profile data",
                    "estimated_rows": "Variable", 
                    "last_updated": "Unknown"
                }
            }
            
        except Exception as e:
            self.logger.error(f"Failed to get table info: {e}")
            return {}
    
    def close(self):
        """Close the Delta Sharing client connection."""
        if self.client:
            self.client = None
            self.logger.info("Delta Sharing client connection closed")
