"""
Configuration management with AWS Secrets Manager integration.
Handles all configuration needs with caching and fallback to environment variables.
"""
import os
import json
import time
import boto3
from typing import Dict, Any, Optional
from botocore.exceptions import ClientError
from .logger import get_logger

logger = get_logger()


class ConfigProvider:
    """Singleton configuration provider with AWS Secrets Manager support."""
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
            
        self.config: Dict[str, Any] = {}
        self.secrets_cache: Dict[str, Any] = {}
        self.last_refresh = 0
        self.cache_ttl = 3600  # 1 hour
        self.region = "ap-southeast-1"
        self.secret_name = "transaction-assistant-config"
        self._initialized = True
        
        # Load AWS config
        self._load_aws_config()
    
    def _load_aws_config(self):
        """Load AWS configuration from aws_config.json if available."""
        aws_config_file = os.path.join(os.getcwd(), 'aws_config.json')
        
        if os.path.exists(aws_config_file):
            try:
                with open(aws_config_file, 'r') as f:
                    aws_config = json.load(f)
                    self.region = aws_config.get('aws_region', self.region)
                    self.secret_name = aws_config.get('aws_secret_name', self.secret_name)
                    logger.info(f"Loaded AWS config: region={self.region}, secret={self.secret_name}")
            except Exception as e:
                logger.warning(f"Could not load aws_config.json: {e}")
    
    def _get_from_secrets_manager(self, secret_name: str) -> Optional[Dict]:
        """Retrieve secret from AWS Secrets Manager."""
        try:
            client = boto3.client('secretsmanager', region_name=self.region)
            response = client.get_secret_value(SecretId=secret_name)
            
            if 'SecretString' in response:
                secret = json.loads(response['SecretString'])
                logger.info(f"Retrieved secret: {secret_name}")
                return secret
        except ClientError as e:
            logger.error(f"Failed to retrieve secret {secret_name}: {e}")
        except Exception as e:
            logger.error(f"Unexpected error retrieving secret: {e}")
        
        return None
    
    def initialize(self):
        """Initialize and load configuration from AWS Secrets Manager."""
        if time.time() - self.last_refresh < self.cache_ttl:
            return  # Use cached config
        
        # Fetch from Secrets Manager
        secrets = self._get_from_secrets_manager(self.secret_name)
        if secrets:
            self.config.update(secrets)
            self.last_refresh = time.time()
            logger.info(f"Configuration loaded with {len(secrets)} keys")
        else:
            logger.warning("No secrets retrieved from AWS Secrets Manager")
    
    def get(self, key: str, default=None) -> Any:
        """Get configuration value."""
        if not self.config or time.time() - self.last_refresh > self.cache_ttl:
            self.initialize()
        
        # Check config cache
        if key in self.config:
            return self.config[key]
        
        # Fallback to environment variable
        return os.environ.get(key, default)
    
    def __getitem__(self, key: str) -> Any:
        value = self.get(key)
        if value is None:
            raise KeyError(f"Configuration key not found: {key}")
        return value


# Global singleton instance
config = ConfigProvider()
