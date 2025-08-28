"""
Configuration settings for the UNICEF Donation Age Analysis ETL Application.

This module provides centralized configuration management using Pydantic settings
for type safety and environment variable integration.
"""

import os
from pathlib import Path
from typing import Optional

from pydantic import BaseSettings, Field, validator


class Settings(BaseSettings):
    """
    Application settings with environment variable support.
    
    All settings can be overridden using environment variables with the same name.
    """
    
    # Application settings
    app_name: str = "UNICEF Donation Age Analysis ETL"
    app_version: str = "1.0.0"
    debug: bool = Field(default=False, env="DEBUG")
    
    # Logging configuration
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    log_format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    # Data source configurations
    delta_sharing_profile_path: Optional[str] = Field(
        default=None, env="DELTA_SHARING_PROFILE_PATH"
    )
    destatis_api_key: Optional[str] = Field(default=None, env="DESTATIS_API_KEY")
    destatis_base_url: str = Field(
        default="https://www-genesis.destatis.de/genesisWS/rest/2020",
        env="DESTATIS_BASE_URL"
    )
    
    # File paths
    data_dir: Path = Field(default=Path("data"), env="DATA_DIR")
    output_dir: Path = Field(default=Path("output"), env="OUTPUT_DIR")
    postal_code_mapping_file: str = Field(
        default="postal_code_mapping.csv", env="POSTAL_CODE_MAPPING_FILE"
    )
    
    # Processing settings
    batch_size: int = Field(default=1000, env="BATCH_SIZE")
    max_retries: int = Field(default=3, env="MAX_RETRIES")
    timeout_seconds: int = Field(default=30, env="TIMEOUT_SECONDS")
    
    # Data validation settings
    enable_data_validation: bool = Field(default=True, env="ENABLE_DATA_VALIDATION")
    strict_mode: bool = Field(default=False, env="STRICT_MODE")
    
    # Visualization settings
    plot_style: str = Field(default="seaborn-v0_8", env="PLOT_STYLE")
    figure_dpi: int = Field(default=300, env="FIGURE_DPI")
    save_format: str = Field(default="png", env="SAVE_FORMAT")
    
    # API rate limiting
    requests_per_minute: int = Field(default=60, env="REQUESTS_PER_MINUTE")
    
    @validator("log_level")
    def validate_log_level(cls, v):
        """Validate log level is one of the allowed values."""
        allowed_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        if v.upper() not in allowed_levels:
            raise ValueError(f"Log level must be one of {allowed_levels}")
        return v.upper()
    
    @validator("data_dir", "output_dir")
    def create_directories(cls, v):
        """Create directories if they don't exist."""
        v.mkdir(parents=True, exist_ok=True)
        return v
    
    @validator("delta_sharing_profile_path")
    def validate_delta_sharing_profile(cls, v):
        """Validate Delta Sharing profile file exists if provided."""
        if v and not Path(v).exists():
            raise ValueError(f"Delta Sharing profile file not found: {v}")
        return v
    
    @property
    def postal_code_mapping_path(self) -> Path:
        """Get the full path to the postal code mapping file."""
        return self.data_dir / self.postal_code_mapping_file
    
    @property
    def delta_sharing_profile_exists(self) -> bool:
        """Check if Delta Sharing profile file exists."""
        return (
            self.delta_sharing_profile_path is not None
            and Path(self.delta_sharing_profile_path).exists()
        )
    
    class Config:
        """Pydantic configuration."""
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# Global settings instance
settings = Settings()


def get_settings() -> Settings:
    """
    Get the global settings instance.
    
    Returns:
        Settings: The application settings instance.
    """
    return settings


def reload_settings() -> Settings:
    """
    Reload settings from environment variables.
    
    Returns:
        Settings: The reloaded settings instance.
    """
    global settings
    settings = Settings()
    return settings
