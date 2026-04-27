import pandas as pd # pyre-ignore[21]
import json
import os
from typing import Optional, Dict, List, Any, cast

def load_data(file_path: str) -> pd.DataFrame:
    """
    Loads stock data from a JSON or CSV file into a Pandas DataFrame.
    
    Args:
        file_path (str): Path to the data file.
        
    Returns:
        pd.DataFrame: DataFrame containing the stock data.
    """
    file_path_str = str(file_path)
    if not os.path.exists(file_path_str):
        raise FileNotFoundError(f"File not found: {file_path_str}")

    _, ext = os.path.splitext(file_path_str)
    
    try:
        if ext.lower() == '.json':
            df: Optional[pd.DataFrame] = None
            try:
                # 1. Try standard pandas load first
                df = pd.read_json(file_path_str)
            except ValueError:
                pass # Proceed to manual parsing

            # 2. If pandas failed or resulted in a weird structure, try manual parsing
            if df is None or not {'date', 'close'}.issubset(df.columns.str.lower()):
                with open(file_path_str, 'r') as f:
                    data = json.load(f)
                
                # Unwrap if it's a dict with a single key containing list, or common keys like "data", "prices"
                if isinstance(data, dict):
                    data_dict: Dict[str, Any] = cast(Dict[str, Any], data)
                    # Check common keys
                    for key in ['data', 'prices', 'history', 'quotes', 'stock_data']:
                        val = data_dict.get(key)
                        if isinstance(val, list):
                            df = pd.DataFrame(val)
                            break
                    
                    # If matches failed, look for value that is a list of logical length
                    if df is None:
                        datasets = [v for v in data_dict.values() if isinstance(v, list) and len(v) > 0]
                        if datasets:
                            # Pick the longest list as it's likely the data
                            best_data = max(datasets, key=len)
                            # Or if it's the "Uneven Arrays" case (Dict of column arrays)
                            try:
                                min_len = min((len(v) for v in data_dict.values() if isinstance(v, list)), default=0)
                                min_len_int = int(min_len)
                                # Fix Pyre slice typing by explicitly typing list
                                trimmed_data = {}
                                for k, v in data_dict.items():
                                    if isinstance(v, list):
                                        lst = cast(List[Any], v)
                                        # Use list comprehension to bypass Pyre slice typing issue
                                        trimmed_data[k] = [x for i, x in enumerate(lst) if i < min_len_int]
                                df = pd.DataFrame(trimmed_data)
                            except Exception:
                                # Fallback to the found list
                                if isinstance(best_data[0], dict):
                                    df = pd.DataFrame(best_data)
                
                elif isinstance(data, list):
                    df = pd.DataFrame(data)

                if df is None:
                     raise ValueError("Could not extract valid data from JSON structure.")

        elif ext.lower() == '.csv':
            df = pd.read_csv(file_path_str)
            # Skip first row if it seems to be metadata (optional heuristic, strictly keeping straightforward for now)
        else:
            raise ValueError("Unsupported file format. Please use JSON or CSV.")
        
        # Tell Pyre that df cannot be None at this point
        assert df is not None, "DataFrame could not be loaded"
        
        # Ensure column names are lowercase for consistency
        df.columns = df.columns.str.lower()
        
        # Check for case variations if standard required columns are missing
        required_columns = {'date', 'open', 'high', 'low', 'close', 'volume'}
        missing = required_columns - set(df.columns)
        
        if missing:
             # Try mapping common aliases
             column_map = {
                 'timestamp': 'date', 'time': 'date', 'dt': 'date',
                 'closing_price': 'close', 'price': 'close',
                 'opening_price': 'open',
                 'vol': 'volume'
             }
             df.rename(columns=column_map, inplace=True)
             
             # Re-check
             missing = required_columns - set(df.columns)
             if missing:
                  raise ValueError(f"Missing required columns: {missing}")

        # Convert date column to datetime
        df['date'] = pd.to_datetime(df['date'])
        df.set_index('date', inplace=True)
        df.sort_index(inplace=True)
        
        return df
        
    except Exception as e:
        raise ValueError(f"Error loading data: {e}")

def validate_data(df: pd.DataFrame) -> bool:
    """
    Validates if the DataFrame has necessary data for analysis.
    """
    if df.empty:
        raise ValueError("Data is empty.")
    # Additional validation checks can be added here
    return True
