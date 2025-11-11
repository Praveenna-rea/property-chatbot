"""
JSON serialization utilities for handling datetime, date, and other non-serializable types.
"""
from datetime import datetime, date
from decimal import Decimal
from typing import Any


def make_json_serializable(obj: Any) -> Any:
    """
    Recursively convert datetime/date objects and other non-JSON-serializable types to strings.
    
    Args:
        obj: Any Python object (dict, list, datetime, date, etc.)
        
    Returns:
        JSON-serializable version of the object
        
    Example:
        >>> from datetime import datetime
        >>> data = {'timestamp': datetime.now(), 'count': 5}
        >>> clean_data = make_json_serializable(data)
        >>> import json
        >>> json.dumps(clean_data)  # Works!
    """
    if isinstance(obj, datetime):
        return obj.isoformat()
    elif isinstance(obj, date):
        return obj.isoformat()
    elif isinstance(obj, Decimal):
        return float(obj)
    elif isinstance(obj, dict):
        return {k: make_json_serializable(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [make_json_serializable(item) for item in obj]
    elif isinstance(obj, tuple):
        return tuple(make_json_serializable(item) for item in obj)
    elif isinstance(obj, set):
        return [make_json_serializable(item) for item in obj]
    return obj
