"""Check the local demo without uploading patient data."""
import numpy as np
from app import app
from services.model_service import predict_all, prepare_metadata_features

if __name__ == "__main__":
    with app.test_client() as client:
        for route in ("/", "/hair-analysis", "/patient-records", "/model-insights"):
            assert client.get(route).status_code == 200, route
    features = prepare_metadata_features({"stress_level": "5", "diet": "average"})
    assert features.tolist() == [[30, 1, 2, 0, 0, 0, 7]]
    result = predict_all(np.zeros((1, 224, 224, 3), dtype=np.float32), features)
    for key in ("cnn", "random_forest", "svm"):
        model = result["all_models"][key]
        assert "error" not in model, model.get("error")
        if key != "cnn":
            assert model["prediction"] in {"High", "Low", "Medium"}
    print("Routes and three model pipelines passed. Accuracy was not tested.")
