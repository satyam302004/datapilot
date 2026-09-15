"""Shared test fixtures for DataPilot tests."""

import pandas as pd
import numpy as np
import pytest


@pytest.fixture
def iris_df():
    """A clean iris-like DataFrame."""
    np.random.seed(42)
    n = 150
    return pd.DataFrame({
        "sepal_length": np.random.uniform(4.0, 8.0, n).round(1),
        "sepal_width": np.random.uniform(2.0, 4.5, n).round(1),
        "petal_length": np.random.uniform(1.0, 7.0, n).round(1),
        "petal_width": np.random.uniform(0.1, 2.5, n).round(1),
        "target": np.random.choice(["setosa", "versicolor", "virginica"], n),
    })


@pytest.fixture
def messy_df():
    """A DataFrame with quality issues for testing."""
    np.random.seed(42)
    n = 100
    data = {
        "age": [np.nan if i % 10 == 0 else np.random.randint(18, 80) for i in range(n)],
        "salary": [np.random.uniform(30000, 120000) for _ in range(n)],
        "city": np.random.choice(["NYC", "LA", "Chicago", "Houston", "Phoenix"], n),
        "constant": ["same"] * n,
        "high_card": [f"val_{i}" for i in range(n)],
    }
    df = pd.DataFrame(data)
    # Add some duplicates
    df = pd.concat([df, df.head(10)], ignore_index=True)
    return df


@pytest.fixture
def empty_df():
    return pd.DataFrame()


@pytest.fixture
def single_col_df():
    return pd.DataFrame({"x": [1, 2, 3, 4, 5]})
