"""Full integration test for DataPilot AI endpoints"""
import requests
import json
import time

BASE = "http://localhost:8000/api"
passed = 0
failed = 0

def test(name, method, url, body=None, params=None):
    global passed, failed
    try:
        if method == "GET":
            r = requests.get(url, params=params)
        elif method == "POST":
            r = requests.post(url, json=body)
        elif method == "DELETE":
            r = requests.delete(url)
        
        ok = r.status_code < 400
        if ok:
            passed += 1
            print(f"  PASS  {name} [{r.status_code}]")
            return r.json() if r.headers.get("content-type", "").startswith("application/json") else r.content
        else:
            failed += 1
            detail = r.json().get("detail", "")[:80] if r.headers.get("content-type", "").startswith("application/json") else ""
            print(f"  FAIL  {name} [{r.status_code}] {detail}")
            return None
    except Exception as e:
        failed += 1
        print(f"  ERROR {name}: {e}")
        return None

print("=== DATA INTELLIGENCE ===")
data = test("Load iris", "POST", f"{BASE}/data/samples/iris")
did = data["id"]
print(f"    Dataset ID: {did}")

test("Columns", "GET", f"{BASE}/data/{did}/columns")
test("Preview", "GET", f"{BASE}/data/{did}/preview")
test("EDA", "GET", f"{BASE}/data/{did}/eda")
test("Validation", "POST", f"{BASE}/validation/dataset/{did}")
test("Quality", "POST", f"{BASE}/quality/dataset/{did}")
test("Profiling", "POST", f"{BASE}/profiling/dataset/{did}")
test("EDA (service)", "POST", f"{BASE}/eda/dataset/{did}")
test("Cleaning", "POST", f"{BASE}/cleaning/dataset/{did}", body={"operations": [{"action": "drop_duplicates"}]})

print("\n=== ML TRAINING ===")
train = test("Train RF", "POST", f"{BASE}/models/train", body={
    "dataset_id": did, "model_type": "random_forest",
    "target_column": "target", "problem_type": "classification"
})
mid = train["model_id"]
print(f"    Model ID: {mid}")

compare = test("Compare models", "POST", f"{BASE}/models/compare", body={
    "dataset_id": did, "model_types": ["logistic_regression", "svm"],
    "target_column": "target", "problem_type": "classification"
})

print("\n=== EXPERIMENTS ===")
test("List experiments", "GET", f"{BASE}/experiments")

print("\n=== EXPLAINABILITY ===")
test("XAI global", "POST", f"{BASE}/explainability/{mid}/global", body={"dataset_id": did})
test("XAI local", "POST", f"{BASE}/explainability/{mid}/local", body={"dataset_id": did, "sample_index": 0})

print("\n=== DECISION INTELLIGENCE ===")
test("Decision summary", "GET", f"{BASE}/decision-intelligence/{mid}/summary", params={"dataset_id": did})
test("What-if", "POST", f"{BASE}/decision-intelligence/{mid}/what-if", body={
    "dataset_id": did, "modified_features": {"sepal length (cm)": 7.0}
})
test("Risk", "GET", f"{BASE}/decision-intelligence/{mid}/risk", params={"dataset_id": did})
test("Recommendations", "POST", f"{BASE}/decision-intelligence/{mid}/recommendations", body={"dataset_id": did})
test("Scenarios", "POST", f"{BASE}/decision-intelligence/{mid}/scenarios", body={
    "dataset_id": did, "scenarios": [{"name": "high sepal", "changes": {"sepal length (cm)": 7.0}}]
})
test("Predict", "POST", f"{BASE}/decision-intelligence/{mid}/predict", body={"dataset_id": did})

print("\n=== BUSINESS DASHBOARD ===")
test("Overview", "GET", f"{BASE}/business-dashboard/overview/{did}")
test("Health", "GET", f"{BASE}/business-dashboard/health/{did}")
test("Models", "GET", f"{BASE}/business-dashboard/models/{did}")
test("Predictions", "GET", f"{BASE}/business-dashboard/predictions/{did}/{mid}")
test("Risk", "GET", f"{BASE}/business-dashboard/risk/{did}/{mid}")
test("Drivers", "GET", f"{BASE}/business-dashboard/drivers/{did}/{mid}")
test("Recommendations", "GET", f"{BASE}/business-dashboard/recommendations/{did}/{mid}")
test("Decision", "GET", f"{BASE}/business-dashboard/decision/{did}")
test("Executive", "GET", f"{BASE}/business-dashboard/executive/{did}")
test("Status", "GET", f"{BASE}/business-dashboard/status/{did}")

print("\n=== REPORTS ===")
test("JSON report", "GET", f"{BASE}/reports/json/{did}")
pdf = test("PDF report", "GET", f"{BASE}/reports/pdf/{did}")

print("\n=== AUTOML ===")
test("Run AutoML", "POST", f"{BASE}/automl/run", body={
    "dataset_id": did, "target_column": "target", "problem_type": "classification"
})

print("\n=== AI COPILOT ===")
test("Copilot chat", "POST", f"{BASE}/copilot/chat", body={
    "message": "What is this dataset about?", "context": {"dataset_id": did}
})

print(f"\n{'='*50}")
print(f"RESULTS: {passed} passed, {failed} failed out of {passed+failed} total")
print(f"{'='*50}")
