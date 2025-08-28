"""
Data joiner for combining datasets from different sources.

This module handles the joining of donation data, population data,
and postal code mapping data using KGS and postal codes as keys.
"""

from typing import Dict, List, Optional, Tuple

import pandas as pd
import numpy as np

from config.settings import get_settings
from src.utils.logger import LoggerMixin, get_logger
from src.utils.helpers import (
    standardize_kgs, validate_kgs, validate_postal_code,
    extract_age_group, calculate_donation_statistics
)

logger = get_logger(__name__)


class DataJoiner(LoggerMixin):
    """
    Data joiner for combining datasets from multiple sources.
    
    This class handles the complex joining logic required to combine
    donation data, population data, and postal code mapping data
    using KGS (Kreisgemeindeschlüssel) and postal codes as keys.
    """
    
    def __init__(self):
        """Initialize the data joiner."""
        self.settings = get_settings()
        self.logger.info("Initialized data joiner")
    
    def join_data(
        self,
        donation_data: pd.DataFrame,
        population_data: Dict[str, pd.DataFrame],
        postal_mapping: pd.DataFrame,
        join_strategy: str = "postal_code"
    ) -> pd.DataFrame:
        """
        Join all datasets into a comprehensive analysis dataset.
        
        Args:
            donation_data: Donation transaction data
            population_data: Dictionary containing population datasets
            postal_mapping: Postal code to KGS mapping data
            join_strategy: Strategy for joining ('postal_code' or 'kgs')
            
        Returns:
            pd.DataFrame: Combined dataset ready for analysis
        """
        self.logger.info("Starting data joining process")
        
        try:
            # Step 1: Prepare donation data
            donation_prepared = self._prepare_donation_data(donation_data)
            
            # Step 2: Prepare postal mapping
            postal_prepared = self._prepare_postal_mapping(postal_mapping)
            
            # Step 3: Prepare population data
            population_prepared = self._prepare_population_data(population_data)
            
            # Step 4: Join datasets based on strategy
            if join_strategy == "postal_code":
                combined_data = self._join_by_postal_code(
                    donation_prepared, postal_prepared, population_prepared
                )
            elif join_strategy == "kgs":
                combined_data = self._join_by_kgs(
                    donation_prepared, postal_prepared, population_prepared
                )
            else:
                raise ValueError(f"Unknown join strategy: {join_strategy}")
            
            # Step 5: Final data enrichment
            enriched_data = self._enrich_combined_data(combined_data)
            
            self.logger.info(f"Successfully joined data: {len(enriched_data)} records")
            return enriched_data
            
        except Exception as e:
            self.logger.error(f"Failed to join data: {e}")
            raise
    
    def _prepare_donation_data(self, donation_data: pd.DataFrame) -> pd.DataFrame:
        """
        Prepare donation data for joining.
        
        Args:
            donation_data: Raw donation data
            
        Returns:
            pd.DataFrame: Prepared donation data
        """
        self.logger.info("Preparing donation data for joining")
        
        df = donation_data.copy()
        
        # Ensure postal codes are clean
        if 'postal_code' in df.columns:
            df['postal_code'] = df['postal_code'].astype(str).str.strip()
            
            # Filter out invalid postal codes
            valid_postal_codes = df['postal_code'].apply(validate_postal_code)
            df = df[valid_postal_codes]
        
        # Add age groups if age is available
        if 'age' in df.columns:
            df['age_group'] = df['age'].apply(extract_age_group)
        
        # Ensure amount is numeric
        if 'amount' in df.columns:
            df['amount'] = pd.to_numeric(df['amount'], errors='coerce')
        
        # Remove rows with missing critical data
        critical_columns = ['postal_code', 'amount']
        initial_count = len(df)
        df = df.dropna(subset=critical_columns)
        
        if len(df) < initial_count:
            self.logger.warning(
                f"Removed {initial_count - len(df)} donation records with missing critical data"
            )
        
        return df
    
    def _prepare_postal_mapping(self, postal_mapping: pd.DataFrame) -> pd.DataFrame:
        """
        Prepare postal code mapping data for joining.
        
        Args:
            postal_mapping: Raw postal mapping data
            
        Returns:
            pd.DataFrame: Prepared postal mapping data
        """
        self.logger.info("Preparing postal code mapping for joining")
        
        df = postal_mapping.copy()
        
        # Standardize KGS codes
        if 'kgs' in df.columns:
            df['kgs_standardized'] = df['kgs'].apply(standardize_kgs)
            
            # Filter out invalid KGS codes
            valid_kgs = df['kgs_standardized'].apply(validate_kgs)
            df = df[valid_kgs]
        
        # Clean postal codes
        if 'postal_code' in df.columns:
            df['postal_code'] = df['postal_code'].astype(str).str.strip()
            
            # Filter out invalid postal codes
            valid_postal_codes = df['postal_code'].apply(validate_postal_code)
            df = df[valid_postal_codes]
        
        # Remove duplicates
        df = df.drop_duplicates(subset=['postal_code'])
        
        return df
    
    def _prepare_population_data(self, population_data: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """
        Prepare population data for joining.
        
        Args:
            population_data: Dictionary containing population datasets
            
        Returns:
            pd.DataFrame: Prepared population data
        """
        self.logger.info("Preparing population data for joining")
        
        # Combine different population datasets
        combined_population = pd.DataFrame()
        
        # Process age distribution by region if available
        if 'age_distribution_by_region' in population_data:
            age_dist_df = population_data['age_distribution_by_region'].copy()
            
            # Standardize KGS codes
            if 'kgs' in age_dist_df.columns:
                age_dist_df['kgs_standardized'] = age_dist_df['kgs'].apply(standardize_kgs)
            
            # Pivot to get age groups as columns
            if 'age_group' in age_dist_df.columns and 'population' in age_dist_df.columns:
                age_pivot = age_dist_df.pivot_table(
                    index='kgs_standardized',
                    columns='age_group',
                    values='population',
                    aggfunc='sum',
                    fill_value=0
                ).reset_index()
                
                # Rename columns to be more descriptive
                age_pivot.columns = [
                    'kgs_standardized' if col == 'kgs_standardized' 
                    else f'pop_{col.replace(" ", "_").lower()}'
                    for col in age_pivot.columns
                ]
                
                combined_population = age_pivot
        
        # Add total population by region if available
        if 'population_by_regions' in population_data:
            region_pop_df = population_data['population_by_regions'].copy()
            
            # Standardize KGS codes
            if 'kgs' in region_pop_df.columns:
                region_pop_df['kgs_standardized'] = region_pop_df['kgs'].apply(standardize_kgs)
            
            # If we already have age distribution data, merge with total population
            if not combined_population.empty:
                combined_population = combined_population.merge(
                    region_pop_df[['kgs_standardized', 'population']],
                    on='kgs_standardized',
                    how='left'
                )
                combined_population = combined_population.rename(columns={'population': 'total_population'})
            else:
                combined_population = region_pop_df[['kgs_standardized', 'population']].rename(
                    columns={'population': 'total_population'}
                )
        
        return combined_population
    
    def _join_by_postal_code(
        self,
        donation_data: pd.DataFrame,
        postal_mapping: pd.DataFrame,
        population_data: pd.DataFrame
    ) -> pd.DataFrame:
        """
        Join datasets using postal codes as the primary key.
        
        Args:
            donation_data: Prepared donation data
            postal_mapping: Prepared postal mapping data
            population_data: Prepared population data
            
        Returns:
            pd.DataFrame: Joined dataset
        """
        self.logger.info("Joining data using postal codes")
        
        # Step 1: Join donation data with postal mapping
        donation_with_kgs = donation_data.merge(
            postal_mapping[['postal_code', 'kgs_standardized', 'region_name']],
            on='postal_code',
            how='left'
        )
        
        # Step 2: Join with population data
        if not population_data.empty:
            combined_data = donation_with_kgs.merge(
                population_data,
                on='kgs_standardized',
                how='left'
            )
        else:
            combined_data = donation_with_kgs
        
        # Log join statistics
        self._log_join_statistics(donation_data, combined_data, "postal_code")
        
        return combined_data
    
    def _join_by_kgs(
        self,
        donation_data: pd.DataFrame,
        postal_mapping: pd.DataFrame,
        population_data: pd.DataFrame
    ) -> pd.DataFrame:
        """
        Join datasets using KGS as the primary key.
        
        Args:
            donation_data: Prepared donation data
            postal_mapping: Prepared postal mapping data
            population_data: Prepared population data
            
        Returns:
            pd.DataFrame: Joined dataset
        """
        self.logger.info("Joining data using KGS")
        
        # Step 1: Join donation data with postal mapping to get KGS
        donation_with_kgs = donation_data.merge(
            postal_mapping[['postal_code', 'kgs_standardized', 'region_name']],
            on='postal_code',
            how='left'
        )
        
        # Step 2: Aggregate donation data by KGS
        donation_aggregated = self._aggregate_donations_by_kgs(donation_with_kgs)
        
        # Step 3: Join with population data
        if not population_data.empty:
            combined_data = donation_aggregated.merge(
                population_data,
                on='kgs_standardized',
                how='left'
            )
        else:
            combined_data = donation_aggregated
        
        # Log join statistics
        self._log_join_statistics(donation_data, combined_data, "kgs")
        
        return combined_data
    
    def _aggregate_donations_by_kgs(self, donation_data: pd.DataFrame) -> pd.DataFrame:
        """
        Aggregate donation data by KGS for regional analysis.
        
        Args:
            donation_data: Donation data with KGS information
            
        Returns:
            pd.DataFrame: Aggregated donation data by KGS
        """
        if 'kgs_standardized' not in donation_data.columns:
            return donation_data
        
        # Group by KGS and calculate statistics
        aggregation_functions = {
            'amount': ['sum', 'mean', 'count', 'std'],
            'donor_id': 'nunique'  # Count unique donors
        }
        
        # Add additional columns if they exist
        if 'age' in donation_data.columns:
            aggregation_functions['age'] = ['mean', 'median']
        
        if 'transaction_date' in donation_data.columns:
            aggregation_functions['transaction_date'] = ['min', 'max']
        
        aggregated = donation_data.groupby('kgs_standardized').agg(aggregation_functions)
        
        # Flatten column names
        aggregated.columns = ['_'.join(col).strip() for col in aggregated.columns.values]
        
        # Reset index
        aggregated = aggregated.reset_index()
        
        # Rename columns for clarity
        column_mapping = {
            'amount_sum': 'total_donation_amount',
            'amount_mean': 'avg_donation_amount',
            'amount_count': 'total_donations',
            'amount_std': 'donation_amount_std',
            'donor_id_nunique': 'unique_donors',
            'age_mean': 'avg_donor_age',
            'age_median': 'median_donor_age',
            'transaction_date_min': 'first_donation_date',
            'transaction_date_max': 'last_donation_date'
        }
        
        aggregated = aggregated.rename(columns=column_mapping)
        
        return aggregated
    
    def _enrich_combined_data(self, combined_data: pd.DataFrame) -> pd.DataFrame:
        """
        Enrich the combined dataset with additional calculated fields.
        
        Args:
            combined_data: Combined dataset
            
        Returns:
            pd.DataFrame: Enriched dataset
        """
        self.logger.info("Enriching combined dataset")
        
        df = combined_data.copy()
        
        # Calculate donation per capita if population data is available
        if 'total_population' in df.columns and 'total_donation_amount' in df.columns:
            df['donation_per_capita'] = df['total_donation_amount'] / df['total_population']
        
        # Calculate age group percentages if available
        age_group_columns = [col for col in df.columns if col.startswith('pop_')]
        if age_group_columns and 'total_population' in df.columns:
            for col in age_group_columns:
                percentage_col = col.replace('pop_', 'pct_')
                df[percentage_col] = (df[col] / df['total_population']) * 100
        
        # Add age group categories for analysis
        if 'avg_donor_age' in df.columns:
            df['donor_age_group'] = df['avg_donor_age'].apply(extract_age_group)
        
        # Calculate donation efficiency metrics
        if 'unique_donors' in df.columns and 'total_donations' in df.columns:
            df['donations_per_donor'] = df['total_donations'] / df['unique_donors']
        
        # Add region type classification
        if 'region_name' in df.columns:
            df['region_type'] = df['region_name'].apply(self._classify_region_type)
        
        return df
    
    def _classify_region_type(self, region_name: str) -> str:
        """
        Classify region type based on region name.
        
        Args:
            region_name: Name of the region
            
        Returns:
            str: Region type classification
        """
        if pd.isna(region_name):
            return "Unknown"
        
        region_lower = region_name.lower()
        
        # German city classifications
        if any(city in region_lower for city in ['berlin', 'hamburg', 'münchen', 'köln', 'frankfurt']):
            return "Major City"
        elif any(city in region_lower for city in ['stadt', 'city']):
            return "City"
        elif any(term in region_lower for term in ['kreis', 'landkreis']):
            return "Rural District"
        else:
            return "Other"
    
    def _log_join_statistics(
        self,
        original_data: pd.DataFrame,
        joined_data: pd.DataFrame,
        join_method: str
    ):
        """
        Log statistics about the join operation.
        
        Args:
            original_data: Original donation data
            joined_data: Data after joining
            join_method: Method used for joining
        """
        original_count = len(original_data)
        joined_count = len(joined_data)
        
        # Calculate join success rate
        if 'kgs_standardized' in joined_data.columns:
            matched_count = joined_data['kgs_standardized'].notna().sum()
            match_rate = (matched_count / original_count) * 100
        else:
            match_rate = 0
        
        self.logger.info(f"Join statistics ({join_method}):")
        self.logger.info(f"  Original records: {original_count}")
        self.logger.info(f"  Joined records: {joined_count}")
        self.logger.info(f"  Match rate: {match_rate:.2f}%")
        
        if match_rate < 80:
            self.logger.warning(f"Low match rate ({match_rate:.2f}%) - check data quality")
    
    def get_join_summary(self, combined_data: pd.DataFrame) -> Dict[str, any]:
        """
        Get a summary of the joined dataset.
        
        Args:
            combined_data: Combined dataset
            
        Returns:
            Dict[str, any]: Summary statistics
        """
        summary = {
            'total_records': len(combined_data),
            'total_donation_amount': combined_data.get('total_donation_amount', pd.Series()).sum(),
            'unique_regions': combined_data.get('kgs_standardized', pd.Series()).nunique(),
            'columns': list(combined_data.columns)
        }
        
        # Add population statistics if available
        if 'total_population' in combined_data.columns:
            summary['total_population'] = combined_data['total_population'].sum()
        
        # Add donation statistics if available
        if 'total_donations' in combined_data.columns:
            summary['total_donations'] = combined_data['total_donations'].sum()
        
        return summary
