#!/usr/bin/env python3
"""
UNICEF Donation Age Analysis ETL Pipeline

Main entry point for the ETL application that analyzes the relationship
between population age distribution and incoming donations in Germany.

This script orchestrates the complete ETL workflow:
1. Extract data from multiple sources
2. Transform and join datasets
3. Create visualizations and reports
"""

import sys
from pathlib import Path
from typing import Dict, Optional

import pandas as pd

from config.settings import get_settings
from src.extractors.delta_sharing_extractor import DeltaSharingExtractor
from src.extractors.destatis_extractor import DestatisExtractor
from src.extractors.csv_extractor import CSVExtractor
from src.transformers.data_joiner import DataJoiner
from src.loaders.visualizer import Visualizer
from src.utils.logger import setup_logging, get_logger
from src.utils.helpers import ensure_directory, create_output_filename


class ETLPipeline:
    """
    Main ETL pipeline for UNICEF donation age analysis.
    
    This class orchestrates the complete ETL workflow including
    data extraction, transformation, and visualization.
    """
    
    def __init__(self):
        """Initialize the ETL pipeline."""
        self.settings = get_settings()
        self.logger = get_logger(__name__)
        
        # Initialize components
        self.delta_extractor = None
        self.destatis_extractor = None
        self.csv_extractor = None
        self.data_joiner = None
        self.visualizer = None
        
        self.logger.info("Initialized ETL pipeline")
    
    def run(self, create_sample_data: bool = False) -> Dict[str, str]:
        """
        Run the complete ETL pipeline.
        
        Args:
            create_sample_data: Whether to create sample data for testing
            
        Returns:
            Dict[str, str]: Dictionary containing paths to generated outputs
        """
        self.logger.info("Starting ETL pipeline execution")
        
        try:
            # Step 1: Extract data
            extracted_data = self._extract_data(create_sample_data)
            
            # Step 2: Transform and join data
            combined_data = self._transform_data(extracted_data)
            
            # Step 3: Create visualizations
            visualizations = self._create_visualizations(combined_data)
            
            # Step 4: Generate summary
            self._generate_summary(extracted_data, combined_data, visualizations)
            
            self.logger.info("ETL pipeline completed successfully")
            return visualizations
            
        except Exception as e:
            self.logger.error(f"ETL pipeline failed: {e}")
            raise
    
    def _extract_data(self, create_sample_data: bool = False) -> Dict[str, pd.DataFrame]:
        """
        Extract data from all sources.
        
        Args:
            create_sample_data: Whether to create sample data for testing
            
        Returns:
            Dict[str, pd.DataFrame]: Dictionary containing extracted datasets
        """
        self.logger.info("Starting data extraction phase")
        
        extracted_data = {}
        
        try:
            # Extract postal code mapping
            self.csv_extractor = CSVExtractor()
            
            if create_sample_data:
                self.logger.info("Creating sample postal code mapping data")
                extracted_data['postal_mapping'] = self.csv_extractor.create_sample_postal_code_mapping()
            else:
                self.logger.info("Extracting postal code mapping data")
                extracted_data['postal_mapping'] = self.csv_extractor.extract()
            
            # Extract donation data (if Delta Sharing profile is available)
            if self.settings.delta_sharing_profile_exists:
                self.logger.info("Extracting donation data via Delta Sharing")
                self.delta_extractor = DeltaSharingExtractor()
                donation_data = self.delta_extractor.extract()
                extracted_data.update(donation_data)
            else:
                self.logger.warning("Delta Sharing profile not found - skipping donation data extraction")
                # Create sample donation data for demonstration
                extracted_data['donations'] = self._create_sample_donation_data()
                extracted_data['donors'] = self._create_sample_donor_data()
            
            # Extract population data
            self.logger.info("Extracting population data from DESTATIS")
            self.destatis_extractor = DestatisExtractor()
            population_data = self.destatis_extractor.extract()
            extracted_data.update(population_data)
            
            # Log extraction summary
            self._log_extraction_summary(extracted_data)
            
            return extracted_data
            
        except Exception as e:
            self.logger.error(f"Data extraction failed: {e}")
            raise
    
    def _transform_data(self, extracted_data: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """
        Transform and join extracted data.
        
        Args:
            extracted_data: Dictionary containing extracted datasets
            
        Returns:
            pd.DataFrame: Combined and transformed dataset
        """
        self.logger.info("Starting data transformation phase")
        
        try:
            # Initialize data joiner
            self.data_joiner = DataJoiner()
            
            # Get required datasets
            donation_data = extracted_data.get('donations', pd.DataFrame())
            population_data = {k: v for k, v in extracted_data.items() if k.startswith('population') or k.startswith('age')}
            postal_mapping = extracted_data.get('postal_mapping', pd.DataFrame())
            
            # Join datasets
            combined_data = self.data_joiner.join_data(
                donation_data=donation_data,
                population_data=population_data,
                postal_mapping=postal_mapping,
                join_strategy="postal_code"
            )
            
            # Save combined data
            output_filename = create_output_filename('combined_data', extension='csv')
            output_path = self.settings.output_dir / output_filename
            combined_data.to_csv(output_path, index=False)
            
            self.logger.info(f"Saved combined data to: {output_path}")
            
            return combined_data
            
        except Exception as e:
            self.logger.error(f"Data transformation failed: {e}")
            raise
    
    def _create_visualizations(self, combined_data: pd.DataFrame) -> Dict[str, str]:
        """
        Create visualizations and reports.
        
        Args:
            combined_data: Combined dataset
            
        Returns:
            Dict[str, str]: Dictionary containing paths to generated visualizations
        """
        self.logger.info("Starting visualization phase")
        
        try:
            # Initialize visualizer
            self.visualizer = Visualizer()
            
            # Create comprehensive analysis
            visualizations = self.visualizer.create_age_donation_analysis(combined_data)
            
            self.logger.info("Visualization phase completed successfully")
            return visualizations
            
        except Exception as e:
            self.logger.error(f"Visualization creation failed: {e}")
            raise
    
    def _generate_summary(self, extracted_data: Dict[str, pd.DataFrame], 
                         combined_data: pd.DataFrame, 
                         visualizations: Dict[str, str]):
        """
        Generate execution summary.
        
        Args:
            extracted_data: Extracted datasets
            combined_data: Combined dataset
            visualizations: Generated visualizations
        """
        self.logger.info("Generating execution summary")
        
        summary = {
            'extraction_summary': {
                'datasets_extracted': len(extracted_data),
                'dataset_names': list(extracted_data.keys()),
                'total_records_extracted': sum(len(df) for df in extracted_data.values())
            },
            'transformation_summary': {
                'combined_records': len(combined_data),
                'combined_columns': len(combined_data.columns),
                'join_summary': self.data_joiner.get_join_summary(combined_data) if self.data_joiner else {}
            },
            'visualization_summary': {
                'visualizations_created': len(visualizations),
                'visualization_types': list(visualizations.keys()),
                'output_files': list(visualizations.values())
            }
        }
        
        # Save summary to file
        summary_filename = create_output_filename('etl_summary', extension='json')
        summary_path = self.settings.output_dir / summary_filename
        
        import json
        with open(summary_path, 'w') as f:
            json.dump(summary, f, indent=2, default=str)
        
        self.logger.info(f"Execution summary saved to: {summary_path}")
        
        # Log summary to console
        self.logger.info("=== ETL PIPELINE SUMMARY ===")
        self.logger.info(f"Datasets extracted: {summary['extraction_summary']['datasets_extracted']}")
        self.logger.info(f"Total records extracted: {summary['extraction_summary']['total_records_extracted']:,}")
        self.logger.info(f"Combined records: {summary['transformation_summary']['combined_records']:,}")
        self.logger.info(f"Visualizations created: {summary['visualization_summary']['visualizations_created']}")
    
    def _log_extraction_summary(self, extracted_data: Dict[str, pd.DataFrame]):
        """
        Log summary of extracted data.
        
        Args:
            extracted_data: Dictionary containing extracted datasets
        """
        self.logger.info("=== DATA EXTRACTION SUMMARY ===")
        
        for dataset_name, df in extracted_data.items():
            self.logger.info(f"{dataset_name}: {len(df):,} records, {len(df.columns)} columns")
            
            # Log sample columns for each dataset
            if len(df.columns) > 0:
                sample_cols = df.columns[:5].tolist()
                self.logger.info(f"  Sample columns: {sample_cols}")
    
    def _create_sample_donation_data(self) -> pd.DataFrame:
        """
        Create sample donation data for testing purposes.
        
        Returns:
            pd.DataFrame: Sample donation data
        """
        self.logger.info("Creating sample donation data")
        
        import numpy as np
        from datetime import datetime, timedelta
        
        # Generate sample data
        np.random.seed(42)
        n_records = 1000
        
        # Sample postal codes from the mapping
        postal_codes = ['10115', '10117', '10119', '20095', '20097', '20099', 
                       '80331', '80335', '80336', '50667', '50668', '50670']
        
        data = {
            'transaction_id': [f'TXN{i:06d}' for i in range(1, n_records + 1)],
            'donor_id': [f'DON{i:06d}' for i in range(1, n_records + 1)],
            'amount': np.random.lognormal(4, 0.5, n_records),  # Log-normal distribution for amounts
            'currency': ['EUR'] * n_records,
            'transaction_date': [
                datetime.now() - timedelta(days=np.random.randint(0, 365))
                for _ in range(n_records)
            ],
            'postal_code': np.random.choice(postal_codes, n_records),
            'donation_type': np.random.choice(['one-time', 'monthly', 'annual'], n_records)
        }
        
        df = pd.DataFrame(data)
        
        # Ensure amounts are reasonable
        df['amount'] = df['amount'].clip(5, 1000)
        
        return df
    
    def _create_sample_donor_data(self) -> pd.DataFrame:
        """
        Create sample donor data for testing purposes.
        
        Returns:
            pd.DataFrame: Sample donor data
        """
        self.logger.info("Creating sample donor data")
        
        import numpy as np
        from datetime import datetime, timedelta
        
        # Generate sample data
        np.random.seed(42)
        n_records = 500
        
        # Sample postal codes from the mapping
        postal_codes = ['10115', '10117', '10119', '20095', '20097', '20099', 
                       '80331', '80335', '80336', '50667', '50668', '50670']
        
        data = {
            'donor_id': [f'DON{i:06d}' for i in range(1, n_records + 1)],
            'age': np.random.normal(45, 15, n_records).clip(18, 85).astype(int),
            'gender': np.random.choice(['M', 'F', 'Other'], n_records),
            'postal_code': np.random.choice(postal_codes, n_records),
            'registration_date': [
                datetime.now() - timedelta(days=np.random.randint(30, 1095))
                for _ in range(n_records)
            ],
            'donor_segment': np.random.choice(['regular', 'premium', 'new'], n_records)
        }
        
        return pd.DataFrame(data)
    
    def cleanup(self):
        """Clean up resources."""
        self.logger.info("Cleaning up ETL pipeline resources")
        
        if self.delta_extractor:
            self.delta_extractor.close()
        
        if self.destatis_extractor:
            self.destatis_extractor.close()


def main():
    """Main entry point for the ETL pipeline."""
    # Set up logging
    log_file = Path("logs/etl_pipeline.log")
    log_file.parent.mkdir(exist_ok=True)
    
    logger = setup_logging(log_file=log_file)
    logger.info("Starting UNICEF Donation Age Analysis ETL Pipeline")
    
    try:
        # Initialize and run pipeline
        pipeline = ETLPipeline()
        
        # Check if we should create sample data
        create_sample = len(sys.argv) > 1 and sys.argv[1] == '--sample'
        
        # Run the pipeline
        results = pipeline.run(create_sample_data=create_sample)
        
        logger.info("ETL pipeline completed successfully!")
        logger.info(f"Generated {len(results)} visualizations:")
        
        for viz_type, filepath in results.items():
            logger.info(f"  {viz_type}: {filepath}")
        
        # Cleanup
        pipeline.cleanup()
        
    except Exception as e:
        logger.error(f"ETL pipeline failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
