"""
DataPilot AI — EDA Service
Clean EDA interface wrapping DataProcessor.
"""

import pandas as pd

from backend.stores import data_processor


def run_eda(df: pd.DataFrame) -> dict:
    """Run full EDA and return structured results."""
    return data_processor.full_eda(df)
