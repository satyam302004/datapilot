"""
DataPilot AI — Pipeline API Routes
Handles preprocessing pipeline execution.
"""

import uuid
from datetime import datetime

from fastapi import APIRouter, HTTPException

from backend.stores import datasets, data_processor

router = APIRouter()


@router.post("/execute")
async def execute_pipeline(config: dict):
    """Execute a complete preprocessing pipeline"""
    try:
        dataset_id = config.get("dataset_id")
        if dataset_id not in datasets:
            raise HTTPException(status_code=404, detail="Dataset not found")

        df = datasets[dataset_id]["df"].copy()
        steps = config.get("steps", [])

        # Execute preprocessing steps
        for step in steps:
            df = data_processor.apply_transform(df, step)

        # Store the transformed dataset
        new_id = str(uuid.uuid4())[:8]
        datasets[new_id] = {
            "id": new_id,
            "name": f"{datasets[dataset_id]['name']} (transformed)",
            "df": df,
            "uploaded_at": datetime.now().isoformat()
        }

        stats = data_processor.get_quick_stats(df)

        return {
            "dataset_id": new_id,
            "stats": stats,
            "rows": len(df),
            "columns": len(df.columns),
            "message": "Pipeline executed successfully!"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
