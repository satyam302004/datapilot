"""
DataPilot AI — Shared In-Memory Stores

Centralizes all in-memory state used by the application.
In future phases, these will be replaced by PostgreSQL persistence.
"""

from backend.core.data_processor import DataProcessor
from backend.core.ml_engine import MLEngine
from backend.core.experiment_tracker import ExperimentTracker

# In-memory data stores
# These will be replaced by PostgreSQL in Phase 2
datasets: dict = {}
trained_models: dict = {}

# Core engine singletons
data_processor = DataProcessor()
ml_engine = MLEngine()
experiment_tracker = ExperimentTracker()
