import json

import joblib
import numpy as np
import pandas as pd
import pytest
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score

from src.config import PROCESSED_DIR
from src.ml.predict import predict_churn
from src.ml.settings import DATA_PATH, INPUT_FEATURES, MODEL_VERSION, MODELS_DIR



MODEL_FILE = MODELS_DIR / f"churn_pipeline_{MODEL_VERSION}.joblib"
META_FILE = MODELS_DIR / f"model_metadata_{MODEL_VERSION}.json"
SPLIT_FILE = PROCESSED_DIR / "train_test_split.csv"


pytestmark = pytest.mark.skipif(not (MODEL_FILE.exists() and SPLIT_FILE.exists() and DATA_PATH.exists()),
                                reason="train first: python -m src.ml.train")


@pytest.fixture(scope="module")
def held_out():
    df, split = pd.read_csv(DATA_PATH), pd.read_csv(SPLIT_FILE)
    test = df[df["customer_id"].isin(split.loc[split["split"] == "test", "customer_id"])].reset_index(drop=True)
    model = joblib.load(MODEL_FILE)
    proba = model.predict_proba(test[INPUT_FEATURES])[:, 1]
    return test, (test["churn"] == "Yes").astype(int).to_numpy(), proba, json.loads(META_FILE.read_text())


def test_train_and_test_customers_never_overlap():
    df, split = pd.read_csv(DATA_PATH), pd.read_csv(SPLIT_FILE)
    train = set(split.loc[split["split"] == "train", "customer_id"])
    test = set(split.loc[split["split"] == "test", "customer_id"])
    assert not train & test and train | test == set(df["customer_id"])


def test_model_discriminates_on_unseen_customers(held_out):
    _, y, proba, _ = held_out
    assert roc_auc_score(y, proba) >= 0.78
    assert average_precision_score(y, proba) >= 0.50             # the churn rate is about 0.27


def test_probabilities_are_calibrated_on_unseen_customers(held_out):
    _, y, proba, _ = held_out
    assert abs(float(proba.mean()) - float(y.mean())) <= 0.03
    assert brier_score_loss(y, proba) <= 0.18


def test_saved_metrics_still_match_the_saved_model_and_data(held_out):
    _, y, proba, meta = held_out
    assert roc_auc_score(y, proba) == pytest.approx(meta["test_metrics_at_threshold"]["roc_auc"], abs=1e-4)


def test_single_record_prediction_matches_batch_prediction(held_out):
    test, _, proba, meta = held_out
    for i in range(5):
        single = predict_churn(test.iloc[i][INPUT_FEATURES].to_dict())
        assert single["churn_probability"] == pytest.approx(proba[i], abs=1e-3)
        assert single["model_version"] == meta["model_version"] and single["prediction_date"]


def test_new_records_with_unseen_category_or_missing_number_still_score(held_out):
    record = held_out[0].iloc[0][INPUT_FEATURES].to_dict()
    for change in ({"payment_method": "Cryptocurrency"}, {"total_charges": np.nan}):
        assert 0.0 <= predict_churn({**record, **change})["churn_probability"] <= 1.0

        