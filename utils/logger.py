"""
Centralized logging module for the application.
"""
import logging
import sys
from typing import Optional

# Global logger instance
_logger: Optional[logging.Logger] = None

def get_logger(name: str = "vector_db", level: int = logging.INFO) -> logging.Logger:
    """
    Get or create a logger instance.
    
    Args:
        name: Logger name
        level: Logging level
        
    Returns:
        Logger instance
    """
    global _logger
    
    if _logger is None:
        _logger = logging.getLogger(name)
        _logger.setLevel(level)
        
        # Create console handler
        handler = logging.StreamHandler(sys.stdout)
        handler.setLevel(level)
        
        # Create formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        handler.setFormatter(formatter)
        
        # Add handler to logger
        _logger.addHandler(handler)
    
    return _logger
