import math
from datetime import date, datetime

import numpy as np
import pandas as pd



def to_jsonable(obj):
    """
    Make anything we return safe for JSON: no NaN, no numpy types, dates as ISO strings.
    """
    
    if obj is None or obj is pd.NaT or obj is pd.NA:
        return None
    
    if isinstance(obj, (bool, np.bool_)):
        return bool(obj)
    
    if isinstance(obj, (int, np.integer)):
        return int(obj)
    
    if isinstance(obj, (float, np.floating)):
        value = float(obj)
        return value if math.isfinite(value) else None
    
    if isinstance(obj, str):
        return obj
    
    if isinstance(obj, (datetime, date, pd.Timestamp)):
        return obj.isoformat()
    
    if isinstance(obj, pd.DataFrame):
        return [to_jsonable(r) for r in obj.to_dict("records")]
    
    if isinstance(obj, pd.Series):
        return to_jsonable(obj.to_dict())
    
    if isinstance(obj, dict):
        return {str(k): to_jsonable(v) for k, v in obj.items()}
    
    if isinstance(obj, (list, tuple, set)):
        return [to_jsonable(v) for v in obj]
    
    return str(obj)

