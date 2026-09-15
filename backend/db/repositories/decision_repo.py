from backend.db.models import DecisionScenario


def create_scenario(db, dataset_id: str, experiment_id: str, scenario_name: str,
                    input_changes: dict, prediction, risk_level: str, risk_score: float) -> DecisionScenario:
    scenario = DecisionScenario(
        dataset_id=dataset_id,
        experiment_id=experiment_id,
        scenario_name=scenario_name,
        input_changes=input_changes,
        prediction=prediction,
        risk_level=risk_level,
        risk_score=risk_score,
    )
    db.add(scenario)
    db.commit()
    db.refresh(scenario)
    return scenario


def list_scenarios_by_dataset(db, dataset_id: str) -> list[DecisionScenario]:
    return db.query(DecisionScenario).filter(DecisionScenario.dataset_id == dataset_id).order_by(DecisionScenario.created_at.desc()).all()


def list_scenarios_by_experiment(db, experiment_id: str) -> list[DecisionScenario]:
    return db.query(DecisionScenario).filter(DecisionScenario.experiment_id == experiment_id).order_by(DecisionScenario.created_at.desc()).all()


def get_scenario(db, scenario_id: str) -> DecisionScenario | None:
    return db.query(DecisionScenario).filter(DecisionScenario.id == scenario_id).first()


def delete_scenario(db, scenario_id: str) -> bool:
    scenario = get_scenario(db, scenario_id)
    if scenario:
        db.delete(scenario)
        db.commit()
        return True
    return False
