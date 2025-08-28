# UNICEF Donation Age Analysis ETL Application

## Overview

This application implements a comprehensive ETL (Extract, Transform, Load) pipeline to analyze the relationship between population age distribution and incoming donations in Germany. The solution processes data from multiple sources and creates visualizations to understand donation patterns across different age groups.

## Project Structure

```
├── README.md                 # Project documentation
├── requirements.txt          # Python dependencies
├── config/
│   ├── __init__.py
│   └── settings.py          # Configuration settings
├── data/
│   └── postal_code_mapping.csv  # Postal code to KGS mapping
├── src/
│   ├── __init__.py
│   ├── extractors/
│   │   ├── __init__.py
│   │   ├── delta_sharing_extractor.py
│   │   ├── destatis_extractor.py
│   │   └── csv_extractor.py
│   ├── transformers/
│   │   ├── __init__.py
│   │   ├── data_joiner.py
│   │   └── data_cleaner.py
│   ├── loaders/
│   │   ├── __init__.py
│   │   └── visualizer.py
│   └── utils/
│       ├── __init__.py
│       ├── logger.py
│       └── helpers.py
├── notebooks/
│   └── data_exploration.ipynb
├── tests/
│   ├── __init__.py
│   ├── test_extractors.py
│   ├── test_transformers.py
│   └── test_loaders.py
├── main.py                  # Main ETL pipeline
└── .env.example            # Environment variables template
```

## Data Sources

### 1. Transactional Donation Data (Delta Sharing)
- Source: UNICEF Databricks database
- Access: Delta Sharing protocol with profile file
- Content: Fictional transactional donation data

### 2. Population Data (DESTATIS API)
- Source: German Federal Statistical Office
- Access: Public API
- Content: Population distribution by age groups and administrative regions

### 3. Postal Code Mapping
- Source: Local CSV file in `/data` directory
- Content: Mapping between German postal codes and KGS (Kreisgemeindeschlüssel)

## Key Features

- **Modular ETL Architecture**: Clean separation of extract, transform, and load operations
- **Data Quality Checks**: Comprehensive validation and cleaning procedures
- **Error Handling**: Robust error handling and logging
- **Configuration Management**: Environment-based configuration
- **Testing**: Unit tests for all components
- **Documentation**: Comprehensive code documentation in English
- **Visualization**: Interactive charts and dashboards

## Installation

1. Clone the repository
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Copy `.env.example` to `.env` and configure your environment variables
4. Place your Delta Sharing profile file in the config directory

## Usage

### Running the Complete Pipeline
```bash
python main.py
```

### Running Individual Components
```python
from src.extractors.delta_sharing_extractor import DeltaSharingExtractor
from src.extractors.destatis_extractor import DestatisExtractor
from src.transformers.data_joiner import DataJoiner
from src.loaders.visualizer import Visualizer

# Extract data
donation_data = DeltaSharingExtractor().extract()
population_data = DestatisExtractor().extract()
postal_mapping = CSVExtractor().extract()

# Transform and join data
joiner = DataJoiner()
combined_data = joiner.join_data(donation_data, population_data, postal_mapping)

# Create visualizations
visualizer = Visualizer()
visualizer.create_age_donation_analysis(combined_data)
```

## Configuration

The application uses environment variables for configuration. Key settings include:

- `DELTA_SHARING_PROFILE_PATH`: Path to Delta Sharing profile file
- `DESTATIS_API_KEY`: API key for German Federal Statistical Office
- `LOG_LEVEL`: Logging level (DEBUG, INFO, WARNING, ERROR)
- `OUTPUT_DIR`: Directory for generated visualizations and reports

## Data Processing Flow

1. **Extract Phase**:
   - Load donation data via Delta Sharing
   - Fetch population data from DESTATIS API
   - Read postal code mapping from CSV

2. **Transform Phase**:
   - Clean and validate all datasets
   - Standardize KGS formats across sources
   - Join datasets using postal codes and KGS

3. **Load Phase**:
   - Generate statistical summaries
   - Create interactive visualizations
   - Export processed data for further analysis

## Output

The application generates:

- **Statistical Reports**: Summary statistics of donation patterns by age group
- **Interactive Visualizations**: Charts showing age-donation relationships
- **Processed Datasets**: Clean, joined datasets for further analysis
- **Log Files**: Detailed processing logs

## Testing

Run the test suite:
```bash
python -m pytest tests/
```

## Contributing

1. Create a feature branch from `dev`
2. Implement your changes
3. Add tests for new functionality
4. Update documentation
5. Submit a pull request

## License

This project is developed for UNICEF data analysis purposes.

## Contact

For technical support or questions about the Delta Sharing profile:
- Markus Franke: markus.franke@unicef.de
- Markus Backes: markus.backes@unicef.de
