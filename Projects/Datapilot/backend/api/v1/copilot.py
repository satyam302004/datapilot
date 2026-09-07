"""
DataPilot AI — AI Copilot API Routes
Handles chat with the AI copilot.
"""

from fastapi import APIRouter
import numpy as np

from backend.stores import datasets, data_processor, experiment_tracker
from backend.core.ai_copilot import AICopilot

router = APIRouter()


@router.post("/chat")
async def copilot_chat(request: dict):
    """AI Copilot chat - provides intelligent ML guidance"""
    message = request.get("message", "")
    context = request.get("context", {})

    # Get dataset context if available
    dataset_id = context.get("dataset_id")
    dataset_info = None
    column_details = None
    sample_rows = None

    if dataset_id and dataset_id in datasets:
        df = datasets[dataset_id]["df"]
        dataset_info = data_processor.get_quick_stats(df)
        dataset_info["name"] = datasets[dataset_id].get("name", "unknown")

        # Provide detailed column info for context
        column_details = data_processor.get_column_info(df)

        # Provide a few sample rows as context (as dicts)
        try:
            preview_df = df.head(5).fillna("null")
            sample_rows = preview_df.to_dict(orient="records")
            # Convert numpy types to native python for JSON
            for row in sample_rows:
                for k, v in row.items():
                    if isinstance(v, (np.integer,)):
                        row[k] = int(v)
                    elif isinstance(v, (np.floating,)):
                        row[k] = float(v)
                    elif isinstance(v, np.bool_):
                        row[k] = bool(v)
        except Exception:
            sample_rows = None

    # Get experiment context
    recent_experiments = experiment_tracker.get_all_experiments()[-5:]

    # Generate intelligent response
    copilot = AICopilot()
    response = copilot.generate_response(
        message=message,
        dataset_info=dataset_info,
        column_details=column_details,
        sample_rows=sample_rows,
        experiments=recent_experiments
    )

    return {"response": response}
