"""
DataPilot AI — Profiling Service
Clean profiling interface wrapping DataProcessor.
"""

import pandas as pd

from backend.stores import data_processor


def profile_dataset(df: pd.DataFrame) -> dict:
    """Return structured profiling results for a dataset."""
    column_info = data_processor.get_column_info(df)
    quick_stats = data_processor.get_quick_stats(df)

    return {
        "overview": quick_stats,
        "columns": column_info,
    }
