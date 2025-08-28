"""
DESTATIS API extractor for German population data.

This module handles data extraction from the German Federal Statistical Office
(DESTATIS) API to obtain population distribution data by age groups.
"""

import json
import time
from datetime import datetime
from typing import Dict, List, Optional, Any

import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from config.settings import get_settings
from src.utils.logger import LoggerMixin, get_logger
from src.utils.helpers import retry_on_exception, validate_dataframe_schema

logger = get_logger(__name__)


class DestatisExtractor(LoggerMixin):
    """
    Extractor for German population data from DESTATIS API.
    
    This class handles the connection to the German Federal Statistical Office
    API and extracts population data by age groups and administrative regions.
    """
    
    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        """
        Initialize the DESTATIS extractor.
        
        Args:
            api_key: DESTATIS API key
            base_url: DESTATIS API base URL
        """
        self.settings = get_settings()
        self.api_key = api_key or self.settings.destatis_api_key
        self.base_url = base_url or self.settings.destatis_base_url
        
        if not self.api_key:
            self.logger.warning(
                "No DESTATIS API key provided. Some endpoints may not be accessible. "
                "Please set DESTATIS_API_KEY environment variable."
            )
        
        # Configure session with retry strategy
        self.session = self._create_session()
        
        self.logger.info(f"Initialized DESTATIS extractor with base URL: {self.base_url}")
    
    def _create_session(self) -> requests.Session:
        """
        Create a requests session with retry strategy and rate limiting.
        
        Returns:
            requests.Session: Configured session
        """
        session = requests.Session()
        
        # Configure retry strategy
        retry_strategy = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
        )
        
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        
        # Set default headers
        session.headers.update({
            'User-Agent': 'UNICEF-ETL/1.0',
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        })
        
        # Add API key if available
        if self.api_key:
            session.headers.update({'Authorization': f'Bearer {self.api_key}'})
        
        return session
    
    @retry_on_exception(max_retries=3, delay=2.0)
    def _make_request(self, endpoint: str, params: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Make a request to the DESTATIS API.
        
        Args:
            endpoint: API endpoint
            params: Query parameters
            
        Returns:
            Dict[str, Any]: API response
        """
        url = f"{self.base_url}/{endpoint}"
        
        try:
            response = self.session.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            # Rate limiting - respect API limits
            time.sleep(1)  # Basic rate limiting
            
            return response.json()
            
        except requests.exceptions.RequestException as e:
            self.logger.error(f"API request failed for {url}: {e}")
            raise
    
    def get_population_by_age_groups(self, year: int = 2023) -> pd.DataFrame:
        """
        Get population data by age groups for Germany.
        
        Args:
            year: Year for population data (default: 2023)
            
        Returns:
            pd.DataFrame: Population data by age groups
        """
        self.logger.info(f"Fetching population data by age groups for year {year}")
        
        try:
            # DESTATIS table ID for population by age groups
            # This would need to be updated with the actual table ID from DESTATIS
            table_id = "12411-0001"  # Example table ID for population data
            
            endpoint = f"data/tablefile/{table_id}"
            params = {
                'year': year,
                'format': 'json'
            }
            
            response_data = self._make_request(endpoint, params)
            
            # Parse the response and convert to DataFrame
            df = self._parse_population_response(response_data)
            
            # Validate and clean the data
            df = self._clean_population_data(df)
            
            self.logger.info(f"Successfully fetched population data: {len(df)} records")
            return df
            
        except Exception as e:
            self.logger.error(f"Failed to fetch population data: {e}")
            raise
    
    def get_population_by_regions(self, year: int = 2023) -> pd.DataFrame:
        """
        Get population data by administrative regions (KGS).
        
        Args:
            year: Year for population data (default: 2023)
            
        Returns:
            pd.DataFrame: Population data by regions
        """
        self.logger.info(f"Fetching population data by regions for year {year}")
        
        try:
            # DESTATIS table ID for population by regions
            # This would need to be updated with the actual table ID from DESTATIS
            table_id = "12411-0002"  # Example table ID for regional population data
            
            endpoint = f"data/tablefile/{table_id}"
            params = {
                'year': year,
                'format': 'json'
            }
            
            response_data = self._make_request(endpoint, params)
            
            # Parse the response and convert to DataFrame
            df = self._parse_regional_response(response_data)
            
            # Validate and clean the data
            df = self._clean_regional_data(df)
            
            self.logger.info(f"Successfully fetched regional population data: {len(df)} records")
            return df
            
        except Exception as e:
            self.logger.error(f"Failed to fetch regional population data: {e}")
            raise
    
    def get_age_distribution_by_region(self, year: int = 2023) -> pd.DataFrame:
        """
        Get age distribution data by administrative regions.
        
        Args:
            year: Year for population data (default: 2023)
            
        Returns:
            pd.DataFrame: Age distribution by regions
        """
        self.logger.info(f"Fetching age distribution by regions for year {year}")
        
        try:
            # DESTATIS table ID for age distribution by regions
            # This would need to be updated with the actual table ID from DESTATIS
            table_id = "12411-0003"  # Example table ID for age distribution data
            
            endpoint = f"data/tablefile/{table_id}"
            params = {
                'year': year,
                'format': 'json'
            }
            
            response_data = self._make_request(endpoint, params)
            
            # Parse the response and convert to DataFrame
            df = self._parse_age_distribution_response(response_data)
            
            # Validate and clean the data
            df = self._clean_age_distribution_data(df)
            
            self.logger.info(f"Successfully fetched age distribution data: {len(df)} records")
            return df
            
        except Exception as e:
            self.logger.error(f"Failed to fetch age distribution data: {e}")
            raise
    
    def extract(self, year: int = 2023) -> Dict[str, pd.DataFrame]:
        """
        Extract all available population data.
        
        Args:
            year: Year for population data (default: 2023)
            
        Returns:
            Dict[str, pd.DataFrame]: Dictionary containing extracted datasets
        """
        self.logger.info(f"Starting comprehensive population data extraction for year {year}")
        
        try:
            results = {}
            
            # Extract population by age groups
            results['population_by_age'] = self.get_population_by_age_groups(year)
            
            # Extract population by regions
            results['population_by_regions'] = self.get_population_by_regions(year)
            
            # Extract age distribution by regions
            results['age_distribution_by_region'] = self.get_age_distribution_by_region(year)
            
            # Log summary statistics
            for dataset_name, df in results.items():
                self.logger.info(f"{dataset_name}: {len(df)} records, {len(df.columns)} columns")
            
            return results
            
        except Exception as e:
            self.logger.error(f"Failed to extract population data: {e}")
            raise
    
    def _parse_population_response(self, response_data: Dict[str, Any]) -> pd.DataFrame:
        """
        Parse population response data into DataFrame.
        
        Args:
            response_data: Raw API response data
            
        Returns:
            pd.DataFrame: Parsed population data
        """
        # This is a placeholder implementation
        # The actual parsing would depend on the DESTATIS API response format
        
        try:
            # Extract the actual data from the response
            if 'data' in response_data:
                data = response_data['data']
            else:
                data = response_data
            
            # Convert to DataFrame
            df = pd.DataFrame(data)
            
            # Rename columns to standard format
            column_mapping = {
                'ALTER': 'age_group',
                'BEVOELKERUNG': 'population',
                'JAHR': 'year',
                'GESCHLECHT': 'gender'
            }
            
            df = df.rename(columns=column_mapping)
            
            return df
            
        except Exception as e:
            self.logger.error(f"Failed to parse population response: {e}")
            raise
    
    def _parse_regional_response(self, response_data: Dict[str, Any]) -> pd.DataFrame:
        """
        Parse regional population response data into DataFrame.
        
        Args:
            response_data: Raw API response data
            
        Returns:
            pd.DataFrame: Parsed regional population data
        """
        try:
            # Extract the actual data from the response
            if 'data' in response_data:
                data = response_data['data']
            else:
                data = response_data
            
            # Convert to DataFrame
            df = pd.DataFrame(data)
            
            # Rename columns to standard format
            column_mapping = {
                'KGS': 'kgs',
                'REGION': 'region_name',
                'BEVOELKERUNG': 'population',
                'JAHR': 'year'
            }
            
            df = df.rename(columns=column_mapping)
            
            return df
            
        except Exception as e:
            self.logger.error(f"Failed to parse regional response: {e}")
            raise
    
    def _parse_age_distribution_response(self, response_data: Dict[str, Any]) -> pd.DataFrame:
        """
        Parse age distribution response data into DataFrame.
        
        Args:
            response_data: Raw API response data
            
        Returns:
            pd.DataFrame: Parsed age distribution data
        """
        try:
            # Extract the actual data from the response
            if 'data' in response_data:
                data = response_data['data']
            else:
                data = response_data
            
            # Convert to DataFrame
            df = pd.DataFrame(data)
            
            # Rename columns to standard format
            column_mapping = {
                'KGS': 'kgs',
                'REGION': 'region_name',
                'ALTER': 'age_group',
                'BEVOELKERUNG': 'population',
                'JAHR': 'year'
            }
            
            df = df.rename(columns=column_mapping)
            
            return df
            
        except Exception as e:
            self.logger.error(f"Failed to parse age distribution response: {e}")
            raise
    
    def _clean_population_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Clean and validate population data.
        
        Args:
            df: Raw population DataFrame
            
        Returns:
            pd.DataFrame: Cleaned population DataFrame
        """
        df_clean = df.copy()
        
        # Ensure population is numeric
        if 'population' in df_clean.columns:
            df_clean['population'] = pd.to_numeric(df_clean['population'], errors='coerce')
        
        # Ensure year is numeric
        if 'year' in df_clean.columns:
            df_clean['year'] = pd.to_numeric(df_clean['year'], errors='coerce')
        
        # Remove rows with missing critical data
        critical_columns = ['age_group', 'population']
        initial_count = len(df_clean)
        df_clean = df_clean.dropna(subset=critical_columns)
        
        if len(df_clean) < initial_count:
            self.logger.warning(
                f"Removed {initial_count - len(df_clean)} rows with missing critical data"
            )
        
        return df_clean
    
    def _clean_regional_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Clean and validate regional population data.
        
        Args:
            df: Raw regional population DataFrame
            
        Returns:
            pd.DataFrame: Cleaned regional population DataFrame
        """
        df_clean = df.copy()
        
        # Ensure population is numeric
        if 'population' in df_clean.columns:
            df_clean['population'] = pd.to_numeric(df_clean['population'], errors='coerce')
        
        # Clean KGS codes
        if 'kgs' in df_clean.columns:
            df_clean['kgs'] = df_clean['kgs'].astype(str).str.strip()
        
        # Remove rows with missing critical data
        critical_columns = ['kgs', 'population']
        initial_count = len(df_clean)
        df_clean = df_clean.dropna(subset=critical_columns)
        
        if len(df_clean) < initial_count:
            self.logger.warning(
                f"Removed {initial_count - len(df_clean)} rows with missing critical data"
            )
        
        return df_clean
    
    def _clean_age_distribution_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Clean and validate age distribution data.
        
        Args:
            df: Raw age distribution DataFrame
            
        Returns:
            pd.DataFrame: Cleaned age distribution DataFrame
        """
        df_clean = df.copy()
        
        # Ensure population is numeric
        if 'population' in df_clean.columns:
            df_clean['population'] = pd.to_numeric(df_clean['population'], errors='coerce')
        
        # Clean KGS codes
        if 'kgs' in df_clean.columns:
            df_clean['kgs'] = df_clean['kgs'].astype(str).str.strip()
        
        # Remove rows with missing critical data
        critical_columns = ['kgs', 'age_group', 'population']
        initial_count = len(df_clean)
        df_clean = df_clean.dropna(subset=critical_columns)
        
        if len(df_clean) < initial_count:
            self.logger.warning(
                f"Removed {initial_count - len(df_clean)} rows with missing critical data"
            )
        
        return df_clean
    
    def get_available_years(self) -> List[int]:
        """
        Get list of available years for population data.
        
        Returns:
            List[int]: List of available years
        """
        try:
            # This would need to be implemented based on the actual DESTATIS API
            # For now, return a reasonable range
            current_year = datetime.now().year
            return list(range(2010, current_year + 1))
            
        except Exception as e:
            self.logger.error(f"Failed to get available years: {e}")
            return []
    
    def close(self):
        """Close the API session."""
        if self.session:
            self.session.close()
            self.logger.info("DESTATIS API session closed")
