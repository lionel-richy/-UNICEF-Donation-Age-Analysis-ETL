"""
Unit tests for data extractors.

This module contains comprehensive tests for all extractor classes
to ensure data extraction functionality works correctly.
"""

import pytest
import pandas as pd
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path

from src.extractors.csv_extractor import CSVExtractor
from src.extractors.delta_sharing_extractor import DeltaSharingExtractor
from src.extractors.destatis_extractor import DestatisExtractor


class TestCSVExtractor:
    """Test cases for CSV extractor."""
    
    def test_init(self, tmp_path):
        """Test CSV extractor initialization."""
        extractor = CSVExtractor(data_dir=tmp_path)
        assert extractor.data_dir == tmp_path
    
    def test_extract_postal_code_mapping_file_not_found(self, tmp_path):
        """Test extraction when file doesn't exist."""
        extractor = CSVExtractor(data_dir=tmp_path)
        
        with pytest.raises(FileNotFoundError):
            extractor.extract_postal_code_mapping()
    
    def test_create_sample_postal_code_mapping(self, tmp_path):
        """Test sample postal code mapping creation."""
        extractor = CSVExtractor(data_dir=tmp_path)
        df = extractor.create_sample_postal_code_mapping()
        
        assert isinstance(df, pd.DataFrame)
        assert len(df) > 0
        assert 'postal_code' in df.columns
        assert 'kgs' in df.columns
        assert 'region_name' in df.columns
    
    def test_validate_csv_structure(self, tmp_path):
        """Test CSV structure validation."""
        extractor = CSVExtractor(data_dir=tmp_path)
        
        # Create a test CSV file
        test_data = pd.DataFrame({
            'postal_code': ['10115', '10117'],
            'kgs': ['11000000', '11000000'],
            'region_name': ['Berlin-Mitte', 'Berlin-Mitte']
        })
        test_file = tmp_path / 'test.csv'
        test_data.to_csv(test_file, index=False)
        
        result = extractor.validate_csv_structure('test.csv')
        
        assert result['valid'] is True
        assert result['rows'] == 2
        assert result['columns'] == 3


class TestDeltaSharingExtractor:
    """Test cases for Delta Sharing extractor."""
    
    @patch('src.extractors.delta_sharing_extractor.Path')
    def test_init_with_profile(self, mock_path):
        """Test initialization with valid profile."""
        mock_path.return_value.exists.return_value = True
        
        extractor = DeltaSharingExtractor(profile_path='test_profile.json')
        assert extractor.profile_path == 'test_profile.json'
    
    @patch('src.extractors.delta_sharing_extractor.Path')
    def test_init_without_profile(self, mock_path):
        """Test initialization without profile."""
        mock_path.return_value.exists.return_value = False
        
        with pytest.raises(FileNotFoundError):
            DeltaSharingExtractor()
    
    @patch('delta_sharing.DataSharingClient')
    def test_initialize_client(self, mock_client):
        """Test client initialization."""
        mock_client.reader.return_value = Mock()
        
        extractor = DeltaSharingExtractor(profile_path='test_profile.json')
        client = extractor._initialize_client()
        
        assert client is not None
        mock_client.reader.assert_called_once_with('test_profile.json')


class TestDestatisExtractor:
    """Test cases for DESTATIS extractor."""
    
    def test_init_with_api_key(self):
        """Test initialization with API key."""
        extractor = DestatisExtractor(api_key='test_key')
        assert extractor.api_key == 'test_key'
    
    def test_init_without_api_key(self):
        """Test initialization without API key."""
        extractor = DestatisExtractor()
        assert extractor.api_key is None
    
    def test_create_session(self):
        """Test session creation."""
        extractor = DestatisExtractor()
        session = extractor._create_session()
        
        assert session is not None
        assert 'User-Agent' in session.headers
        assert 'Accept' in session.headers
    
    @patch('src.extractors.destatis_extractor.requests.Session')
    def test_make_request(self, mock_session):
        """Test API request making."""
        mock_response = Mock()
        mock_response.json.return_value = {'data': 'test'}
        mock_response.raise_for_status.return_value = None
        
        mock_session_instance = Mock()
        mock_session_instance.get.return_value = mock_response
        mock_session.return_value = mock_session_instance
        
        extractor = DestatisExtractor()
        result = extractor._make_request('test_endpoint')
        
        assert result == {'data': 'test'}
    
    def test_parse_population_response(self):
        """Test population response parsing."""
        extractor = DestatisExtractor()
        
        test_response = {
            'data': [
                {'ALTER': '18-24', 'BEVOELKERUNG': 1000, 'JAHR': 2023},
                {'ALTER': '25-34', 'BEVOELKERUNG': 2000, 'JAHR': 2023}
            ]
        }
        
        df = extractor._parse_population_response(test_response)
        
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 2
        assert 'age_group' in df.columns
        assert 'population' in df.columns


@pytest.fixture
def sample_donation_data():
    """Sample donation data for testing."""
    return pd.DataFrame({
        'transaction_id': ['TXN001', 'TXN002'],
        'donor_id': ['DON001', 'DON002'],
        'amount': [100.0, 200.0],
        'currency': ['EUR', 'EUR'],
        'transaction_date': ['2023-01-01', '2023-01-02'],
        'postal_code': ['10115', '10117'],
        'donation_type': ['one-time', 'monthly']
    })


@pytest.fixture
def sample_population_data():
    """Sample population data for testing."""
    return pd.DataFrame({
        'kgs': ['11000000', '02000000'],
        'age_group': ['18-24', '25-34'],
        'population': [1000, 2000],
        'year': [2023, 2023]
    })


@pytest.fixture
def sample_postal_mapping():
    """Sample postal mapping data for testing."""
    return pd.DataFrame({
        'postal_code': ['10115', '10117'],
        'kgs': ['11000000', '11000000'],
        'region_name': ['Berlin-Mitte', 'Berlin-Mitte']
    })
