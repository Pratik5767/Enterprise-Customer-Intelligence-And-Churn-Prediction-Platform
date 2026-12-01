"""
Validate the saved model on the held-out customers and write reports/unseen_validation.md.
"""

import json

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

from src.analysis.run_eda import md_table
from src.config import PROCESSED_DIR, REPORTS_DIR
from src.ml.business import business_outcome
from src.ml.evaluate import evaluate
from src.ml.settings import DATA_PATH, INPUT_FEATURES, MODEL_VERSION, MODELS_DIR



def main(n_boot: int = 500, seed: int = 42) -> None:
    meta = json.loads((MODELS_DIR / f"model_metadata_{MODEL_VERSION}.json").read_text())
    model = joblib.load(MODELS_DIR / f"churn_pipeline_{MODEL_VERSION}.joblib")
    df, split = pd.read_csv(DATA_PATH), pd.read_csv(PROCESSED_DIR / "train_test_split.csv")
    
    test = df[df["customer_id"].isin(split.loc[split["split"] == "test", "customer_id"])].reset_index(drop=True)

    y = (test["churn"] == "Yes").astype(int).to_numpy()
    proba = model.predict_proba(test[INPUT_FEATURES])[:, 1]
    thr = meta["threshold"]
    
    m = evaluate(y, proba, thr)

    rng, n, boots = np.random.default_rng(seed), len(y), {"roc_auc": [], "pr_auc": []}
    
    for _ in range(n_boot):
        idx = rng.integers(0, n, n)
        if y[idx].min() == y[idx].max():
            continue
        boots["roc_auc"].append(roc_auc_score(y[idx], proba[idx]))
        boots["pr_auc"].append(average_precision_score(y[idx], proba[idx]))
    
    ci = {k: np.percentile(v, [2.5, 97.5]) for k, v in boots.items()}

    d = pd.DataFrame({"p": proba, "y": y})
    d["decile"] = pd.qcut(d["p"].rank(method="first"), 10, labels=range(1, 11)).astype(int)
    table = (d.groupby("decile").agg(customers=("y", "size"), mean_predicted=("p", "mean"),
                                     actual_churn_rate=("y", "mean")).iloc[::-1].reset_index().round(3))
    top10 = float(table["actual_churn_rate"].iloc[0] / y.mean())
    top20 = float(d.sort_values("p", ascending=False).head(int(0.2 * n))["y"].mean() / y.mean())

    ba = meta["business_assumptions"]
    biz = business_outcome(y, proba, test["monthly_charges"].to_numpy() * ba["horizon_months"], thr,
                           contact_cost=ba["contact_cost"], success_rate=ba["success_rate"])
    matches = abs(m["roc_auc"] - meta["test_metrics_at_threshold"]["roc_auc"]) < 1e-4

    L = ["# Validation on Unseen Customers", "",
         f"Model {meta['model_name']} ({meta['model_version']}), trained {meta['trained_at'][:10]}. "
         f"{n:,} held-out customers that were never used for fitting, calibration or choosing the threshold "
         f"({100 * y.mean():.1f}% churned).", "",
         "## Discrimination and calibration", "",
         md_table(pd.DataFrame([
             ("ROC-AUC", f"{m['roc_auc']:.3f}", f"{ci['roc_auc'][0]:.3f} to {ci['roc_auc'][1]:.3f}"),
             ("PR-AUC", f"{m['pr_auc']:.3f}", f"{ci['pr_auc'][0]:.3f} to {ci['pr_auc'][1]:.3f}"),
             ("Brier score (lower is better)", f"{m['brier']:.3f}", ""),
             ("Mean predicted vs actual churn", f"{proba.mean():.3f} vs {y.mean():.3f}", "")],
             columns=["measure", "value", "95% bootstrap interval"])), "",
         f"## At the review threshold ({thr:.2f})", "",
         md_table(pd.DataFrame([("Precision", f"{m['precision']:.2f}"), ("Recall", f"{m['recall']:.2f}"),
                                ("F1", f"{m['f1']:.2f}"),
                                ("Contacted", f"{biz['contacted']:,} ({100 * biz['contacted_share']:.1f}%)"),
                                ("False alarms", f"{m['fp']:,}"), ("Missed churners", f"{m['fn']:,}"),
                                ("Net benefit (placeholder cost assumptions)", f"{biz['net_benefit']:,.0f}")],
                               columns=["measure", "value"])), "",
         "## Does a higher score mean more churn? (deciles, highest risk first)", "", md_table(table), "",
         f"Lift: the riskiest 10% churn at {top10:.1f}x the average rate and the riskiest 20% at {top20:.1f}x.", "",
         "## Reproducibility check", "",
         f"- Recomputed ROC-AUC matches the value saved at training time: **{'yes' if matches else 'NO: the data or model has changed since training'}**", "",
         "## What this does and does not show", "",
         "- The split is random, not by date, so this tests performance on different customers from the same period, "
         "not on future customers. Re-validate on a later period before trusting the model over time.",
         "- Intervals show sampling uncertainty from the test-set size only.",
         "- Business figures use placeholder costs, not measured ones."]
    
    path = REPORTS_DIR / "unseen_validation.md"
    path.write_text("\n".join(L), encoding="utf-8")
    print(f"Wrote {path} | ROC-AUC {m['roc_auc']:.3f} ({ci['roc_auc'][0]:.3f}-{ci['roc_auc'][1]:.3f}) | "
          f"PR-AUC {m['pr_auc']:.3f} | top-decile lift {top10:.1f}x")




if __name__ == "__main__":
    main()