import json
import math
from datetime import timedelta
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from django.conf import settings
from django.db import transaction as db_transaction
from django.utils import timezone
from imblearn.over_sampling import SMOTE
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
import xgboost as xgb
import shap

from apps.detection.models import (
    FraudAlert,
    FraudDetectionRule,
    FraudRiskAssessment,
    ModelConfiguration,
    ModelEvaluationResult,
    ModelTrainingRun,
)
from apps.notifications.utils import create_notification
from apps.transactions.models import Customer, Transaction

FEATURE_COLUMNS = [
    "log_amount",
    "amount_to_avg_ratio",
    "amount_z_score",
    "account_age_days",
    "hour_of_day",
    "is_night",
    "is_weekend",
    "is_unusual_location",
    "is_new_device",
    "recent_tx_count_1h",
    "recent_failed_count_24h",
    "is_failed_attempt",
    "is_flagged_customer",
    "tx_type_risk",
    "payment_method_risk",
    "merchant_category_risk",
]

TX_TYPE_RISK_MAP = {
    "WIRE_TRANSFER": 0.85,
    "INTERNATIONAL_TRANSFER": 0.90,
    "CRYPTO_PURCHASE": 0.95,
    "CASH_ADVANCE": 0.75,
    "ONLINE_TRANSFER": 0.55,
    "CARD_PAYMENT": 0.35,
    "UPI": 0.25,
    "POS_PURCHASE": 0.20,
    "ATM_WITHDRAWAL": 0.50,
    "BILL_PAYMENT": 0.15,
}

PAYMENT_METHOD_RISK_MAP = {
    "WIRE": 0.80,
    "SWIFT": 0.85,
    "CRYPTO_WALLET": 0.90,
    "CREDIT_CARD": 0.45,
    "DEBIT_CARD": 0.35,
    "NET_BANKING": 0.40,
    "UPI": 0.25,
    "ACH": 0.30,
    "WALLET": 0.40,
}

MERCHANT_RISK_MAP = {
    "CRYPTO_EXCHANGE": 0.90,
    "GAMBLING": 0.85,
    "LUXURY_GOODS": 0.70,
    "ELECTRONICS": 0.55,
    "TRAVEL": 0.50,
    "JEWELRY": 0.75,
    "WIRE_SERVICES": 0.80,
    "RETAIL": 0.25,
    "GROCERIES": 0.10,
    "UTILITIES": 0.10,
    "DINING": 0.15,
    "HEALTHCARE": 0.15,
}


def get_artifacts_dir() -> Path:
    path = Path(settings.ML_ARTIFACTS_DIR)
    path.mkdir(parents=True, exist_ok=True)
    return path


def extract_feature_vector(tx: Transaction, customer: Customer, recent_txs=None) -> dict:
    """
    Extracts deterministic, leakage-free numerical features for a transaction
    relative to the customer's baseline profile and recent activity window.
    """
    amount = float(tx.amount or 0)
    hist_avg = float(tx.customer_historical_avg or customer.avg_transaction_amount or 0)
    hist_std = float(customer.std_transaction_amount or 0)

    baseline_denom = max(hist_avg, 250.0)
    amount_to_avg_ratio = min(amount / baseline_denom, 100.0)
    amount_z_score = max(min((amount - hist_avg) / max(hist_std, 250.0), 50.0), -10.0) if hist_avg > 0 else 0.0

    ts = tx.timestamp
    hour = ts.hour if ts else 12
    is_night = 1.0 if (0 <= hour < 5) else 0.0
    is_weekend = 1.0 if (ts and ts.weekday() >= 5) else 0.0

    pref_locs = set(customer.preferred_locations or [])
    if customer.home_location:
        pref_locs.add(customer.home_location)
    is_unusual_location = 1.0 if (len(pref_locs) > 0 and tx.origin_location and tx.origin_location not in pref_locs and customer.total_transactions >= 2) else 0.0

    known_devices = set(customer.known_devices or [])
    is_new_device = 1.0 if (len(known_devices) > 0 and tx.device_id and tx.device_id not in known_devices and customer.total_transactions >= 2) else 0.0

    if recent_txs is None:
        one_hour_ago = ts - timedelta(hours=1)
        day_ago = ts - timedelta(hours=24)
        recent_qs = Transaction.objects.filter(
            customer=customer,
            timestamp__gte=day_ago,
            timestamp__lte=ts,
        ).exclude(pk=tx.pk)
        recent_tx_count_1h = recent_qs.filter(timestamp__gte=one_hour_ago).count()
        recent_failed_count_24h = recent_qs.filter(is_failed_attempt=True).count()
    else:
        one_hour_ago = ts - timedelta(hours=1)
        day_ago = ts - timedelta(hours=24)
        recent_tx_count_1h = sum(1 for r in recent_txs if one_hour_ago <= r.timestamp <= ts and r.pk != tx.pk)
        recent_failed_count_24h = sum(1 for r in recent_txs if day_ago <= r.timestamp <= ts and r.is_failed_attempt and r.pk != tx.pk)

    tx_type_key = (tx.transaction_type or "").upper().replace(" ", "_")
    pm_key = (tx.payment_method or "").upper().replace(" ", "_")
    mc_key = (tx.merchant_category or "").upper().replace(" ", "_")

    return {
        "log_amount": math.log1p(max(amount, 0.0)),
        "amount_to_avg_ratio": round(amount_to_avg_ratio, 4),
        "amount_z_score": round(amount_z_score, 4),
        "account_age_days": float(tx.account_age_days or customer.account_age_days or 365),
        "hour_of_day": float(hour),
        "is_night": is_night,
        "is_weekend": is_weekend,
        "is_unusual_location": is_unusual_location,
        "is_new_device": is_new_device,
        "recent_tx_count_1h": float(recent_tx_count_1h),
        "recent_failed_count_24h": float(recent_failed_count_24h),
        "is_failed_attempt": 1.0 if tx.is_failed_attempt else 0.0,
        "is_flagged_customer": 1.0 if customer.is_flagged else 0.0,
        "tx_type_risk": TX_TYPE_RISK_MAP.get(tx_type_key, 0.40),
        "payment_method_risk": PAYMENT_METHOD_RISK_MAP.get(pm_key, 0.40),
        "merchant_category_risk": MERCHANT_RISK_MAP.get(mc_key, 0.35),
    }


def evaluate_rules(tx: Transaction, customer: Customer, features: dict, rules_qs=None) -> tuple[float, list[dict], list[str]]:
    """Evaluates active fraud detection rules and returns (rule_score 0-100, triggered_rules, indicators)."""
    if rules_qs is None:
        inst_rules = FraudDetectionRule.objects.filter(institution=tx.institution, is_enabled=True)
        global_rules = FraudDetectionRule.objects.filter(institution__isnull=True, is_enabled=True)
        rules = list(inst_rules) + [r for r in global_rules if not inst_rules.filter(rule_type=r.rule_type).exists()]
    else:
        rules = rules_qs

    triggered = []
    indicators = []
    total_points = 0.0
    amount = float(tx.amount or 0)
    hist_avg = float(tx.customer_historical_avg or customer.avg_transaction_amount or 0)

    for rule in rules:
        hit = False
        reason = ""
        rtype = rule.rule_type
        thresh = float(rule.threshold_value)

        if rtype == FraudDetectionRule.RULE_HIGH_AMOUNT:
            if hist_avg > 0 and features["amount_to_avg_ratio"] >= thresh:
                hit = True
                reason = f"Amount ₹{amount:,.2f} is {features['amount_to_avg_ratio']:.1f}x customer baseline avg (₹{hist_avg:,.2f})"
            elif hist_avg == 0 and amount >= 50000:
                hit = True
                reason = f"High initial transaction amount ₹{amount:,.2f} without established baseline"
        elif rtype == FraudDetectionRule.RULE_VELOCITY:
            if features["recent_tx_count_1h"] >= thresh:
                hit = True
                reason = f"{int(features['recent_tx_count_1h'])} transactions within 1 hour (threshold {int(thresh)})"
        elif rtype == FraudDetectionRule.RULE_UNUSUAL_LOCATION:
            if features["is_unusual_location"] >= 1.0:
                hit = True
                reason = f"Origin location '{tx.origin_location}' deviates from customer preferred locations ({', '.join((customer.preferred_locations or [customer.home_location])[:3])})"
        elif rtype == FraudDetectionRule.RULE_SUDDEN_SPIKE:
            if features["amount_z_score"] >= thresh:
                hit = True
                reason = f"Spending spike z-score {features['amount_z_score']:.2f} exceeds {thresh:.1f} SD"
        elif rtype == FraudDetectionRule.RULE_FAILED_ATTEMPTS:
            if features["recent_failed_count_24h"] >= thresh or (tx.is_failed_attempt and features["recent_failed_count_24h"] >= max(1, thresh - 1)):
                hit = True
                reason = f"Multiple failed payment attempts ({int(features['recent_failed_count_24h'])} in 24h)"
        elif rtype == FraudDetectionRule.RULE_FLAGGED_ACCOUNT:
            if customer.is_flagged:
                hit = True
                reason = f"Customer {customer.customer_id} has prior fraud/AML flag"
        elif rtype == FraudDetectionRule.RULE_NEW_DEVICE_IP:
            if features["is_new_device"] >= 1.0:
                hit = True
                reason = f"Unrecognized device '{tx.device_id}' not in customer's known devices"
        elif rtype == FraudDetectionRule.RULE_NIGHT_HIGH_VALUE:
            if features["is_night"] >= 1.0 and amount >= thresh:
                hit = True
                reason = f"Off-hours ({int(features['hour_of_day']):02d}:00) high-value transfer ₹{amount:,.2f}"

        if hit:
            total_points += float(rule.weight_points)
            triggered.append({
                "rule_id": str(rule.id),
                "name": rule.name,
                "rule_type": rule.rule_type,
                "severity": rule.severity,
                "weight_points": rule.weight_points,
                "reason": reason,
            })
            indicators.append(reason)

    rule_score = min(100.0, round(total_points, 2))
    return rule_score, triggered, indicators


def _load_artifact(model_type: str):
    path = get_artifacts_dir() / f"{model_type.lower()}.joblib"
    if path.exists():
        try:
            return joblib.load(path)
        except Exception:
            return None
    return None


def _save_artifact(model_type: str, payload: dict) -> str:
    path = get_artifacts_dir() / f"{model_type.lower()}.joblib"
    joblib.dump(payload, path)
    return str(path)


def _compute_metrics(y_true, y_pred, y_prob):
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
    tn, fp, fn, tp = [int(x) for x in cm.ravel()]
    fpr = fp / (fp + tn) if (fp + tn) > 0 else 0.0
    fnr = fn / (fn + tp) if (fn + tp) > 0 else 0.0

    roc_auc = None
    pr_auc = None
    roc_points = []
    pr_points = []
    if len(np.unique(y_true)) > 1 and y_prob is not None:
        roc_auc = round(float(roc_auc_score(y_true, y_prob)), 4)
        pr_auc = round(float(average_precision_score(y_true, y_prob)), 4)
        fpr_arr, tpr_arr, _ = roc_curve(y_true, y_prob)
        step = max(1, len(fpr_arr) // 25)
        roc_points = [{"fpr": round(float(a), 4), "tpr": round(float(b), 4)} for a, b in zip(fpr_arr[::step], tpr_arr[::step])]
        if roc_points[-1]["fpr"] != 1.0:
            roc_points.append({"fpr": 1.0, "tpr": 1.0})

        prec_arr, rec_arr, _ = precision_recall_curve(y_true, y_prob)
        step_p = max(1, len(prec_arr) // 25)
        pr_points = [{"recall": round(float(r), 4), "precision": round(float(p), 4)} for p, r in zip(prec_arr[::step_p], rec_arr[::step_p])]

    return {
        "sample_count": int(len(y_true)),
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "roc_auc": roc_auc,
        "pr_auc": pr_auc,
        "false_positive_rate": round(float(fpr), 4),
        "false_negative_rate": round(float(fnr), 4),
        "confusion_matrix": {"tn": tn, "fp": fp, "fn": fn, "tp": tp},
        "roc_curve": roc_points,
        "pr_curve": pr_points,
    }


def build_feature_dataframe(queryset) -> tuple[pd.DataFrame, pd.Series, list[Transaction]]:
    txs = list(queryset.select_related("customer", "institution").order_by("timestamp"))
    # Pre-group by customer for fast O(N) velocity lookback
    by_cust = {}
    for tx in txs:
        by_cust.setdefault(tx.customer_id, []).append(tx)

    rows = []
    labels = []
    for tx in txs:
        feats = extract_feature_vector(tx, tx.customer, recent_txs=by_cust.get(tx.customer_id, []))
        rows.append(feats)
        labels.append(tx.ground_truth_label)
    df = pd.DataFrame(rows, columns=FEATURE_COLUMNS).fillna(0.0) if rows else pd.DataFrame(columns=FEATURE_COLUMNS)
    y = pd.Series(labels)
    return df, y, txs


def train_models(trained_by=None, model_types=None) -> dict:
    """
    Trains Isolation Forest (unsupervised) and Random Forest + XGBoost (supervised,
    only when labeled data with both classes is available).
    Applies Stratified 70/15/15 split and SMOTE strictly on the training split.
    """
    all_txs = Transaction.objects.all()
    if all_txs.count() < 20:
        return {"status": "INSUFFICIENT_DATA", "detail": "At least 20 transactions are required to train models."}

    df_all, y_all, tx_list = build_feature_dataframe(all_txs)
    requested = set(model_types or [
        ModelConfiguration.MODEL_ISOLATION_FOREST,
        ModelConfiguration.MODEL_RANDOM_FOREST,
        ModelConfiguration.MODEL_XGBOOST,
    ])
    version_tag = timezone.now().strftime("v%Y%m%d.%H%M")
    results = {}

    # 1. Isolation Forest (unsupervised)
    if ModelConfiguration.MODEL_ISOLATION_FOREST in requested:
        cfg = ModelConfiguration.objects.filter(model_type=ModelConfiguration.MODEL_ISOLATION_FOREST).first()
        hp = cfg.hyperparameters if cfg else {}
        contamination = float(hp.get("contamination", 0.08))
        n_estimators = int(hp.get("n_estimators", 150))

        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(df_all.values)
        iso = IsolationForest(
            n_estimators=n_estimators,
            contamination=min(max(contamination, 0.01), 0.45),
            random_state=42,
            n_jobs=-1,
        )
        iso.fit(X_scaled)
        raw_scores = -iso.decision_function(X_scaled)
        min_s, max_s = float(np.min(raw_scores)), float(np.max(raw_scores))
        artifact_path = _save_artifact(
            ModelConfiguration.MODEL_ISOLATION_FOREST,
            {"model": iso, "scaler": scaler, "min_score": min_s, "max_score": max_s, "version": version_tag},
        )
        run = ModelTrainingRun.objects.create(
            model_type=ModelConfiguration.MODEL_ISOLATION_FOREST,
            model_version=version_tag,
            status=ModelTrainingRun.STATUS_COMPLETED,
            dataset_size=len(df_all),
            labeled_count=int(y_all.notna().sum()),
            fraud_count=int((y_all == 1).sum()),
            split_strategy="Unsupervised Full-Corpus Fit (Evaluated on Labeled Holdout if available)",
            smote_applied_on_train_only=False,
            artifact_path=artifact_path,
            feature_names=FEATURE_COLUMNS,
            trained_by=trained_by,
        )

        labeled_mask = y_all.isin([0, 1]).values
        if labeled_mask.sum() >= 20 and len(np.unique(y_all[labeled_mask])) == 2:
            y_lab = y_all[labeled_mask].astype(int).values
            norm_scores = np.clip((raw_scores[labeled_mask] - min_s) / max(max_s - min_s, 1e-6), 0.0, 1.0)
            y_pred_iso = (iso.predict(X_scaled[labeled_mask]) == -1).astype(int)
            metrics = _compute_metrics(y_lab, y_pred_iso, norm_scores)
            ModelEvaluationResult.objects.create(
                training_run=run,
                model_type=ModelConfiguration.MODEL_ISOLATION_FOREST,
                split_type=ModelEvaluationResult.SPLIT_TEST,
                **metrics,
            )
            results["ISOLATION_FOREST"] = {"status": "COMPLETED", "run_id": str(run.id), "metrics": metrics}
        else:
            results["ISOLATION_FOREST"] = {"status": "COMPLETED", "run_id": str(run.id), "metrics": None}

    # 2. Supervised Models (Random Forest & XGBoost) — strictly require labeled data!
    labeled_mask = y_all.isin([0, 1]).values
    df_lab = df_all.loc[labeled_mask].reset_index(drop=True)
    y_lab = y_all.loc[labeled_mask].astype(int).reset_index(drop=True)
    tx_lab = [tx for tx, keep in zip(tx_list, labeled_mask) if keep]

    has_valid_supervised_data = len(df_lab) >= 30 and y_lab.nunique() == 2 and (y_lab == 1).sum() >= 6 and (y_lab == 0).sum() >= 6

    if not has_valid_supervised_data:
        for sup_type in (ModelConfiguration.MODEL_RANDOM_FOREST, ModelConfiguration.MODEL_XGBOOST):
            if sup_type in requested:
                ModelTrainingRun.objects.create(
                    model_type=sup_type,
                    model_version=version_tag,
                    status=ModelTrainingRun.STATUS_NO_LABELED_DATA,
                    dataset_size=len(df_all),
                    labeled_count=len(df_lab),
                    fraud_count=int((y_lab == 1).sum()),
                    notes="Supervised training skipped: insufficient labeled fraud/legitimate examples.",
                    feature_names=FEATURE_COLUMNS,
                    trained_by=trained_by,
                )
                results[sup_type] = {
                    "status": "NO_LABELED_DATA",
                    "detail": "Supervised model requires labeled training data with both legitimate and fraud classes.",
                }
        return results

    # Stratified 70% Train, 15% Val, 15% Test — split BEFORE any oversampling!
    indices = np.arange(len(df_lab))
    idx_train, idx_temp, y_train, y_temp = train_test_split(
        indices, y_lab.values, test_size=0.30, stratify=y_lab.values, random_state=42
    )
    idx_val, idx_test, y_val, y_test = train_test_split(
        idx_temp, y_temp, test_size=0.50, stratify=y_temp, random_state=42
    )

    X_train_raw = df_lab.iloc[idx_train].values
    X_val = df_lab.iloc[idx_val].values
    X_test = df_lab.iloc[idx_test].values

    # Apply SMOTE strictly on training split if requested and minority class >= 6
    cfg_rf = ModelConfiguration.objects.filter(model_type=ModelConfiguration.MODEL_RANDOM_FOREST).first()
    use_smote = cfg_rf.use_smote if cfg_rf else True
    smote_applied = False
    X_train, y_train_fit = X_train_raw, y_train
    if use_smote and (y_train == 1).sum() >= 6 and (y_train == 0).sum() > (y_train == 1).sum():
        k_neighbors = min(5, int((y_train == 1).sum()) - 1)
        if k_neighbors >= 1:
            sm = SMOTE(random_state=42, k_neighbors=k_neighbors)
            X_train, y_train_fit = sm.fit_resample(X_train_raw, y_train)
            smote_applied = True

    def _run_supervised(m_type: str, estimator, feat_imp_arr, shap_vals_sample):
        run = ModelTrainingRun.objects.create(
            model_type=m_type,
            model_version=version_tag,
            status=ModelTrainingRun.STATUS_COMPLETED,
            dataset_size=len(df_all),
            labeled_count=len(df_lab),
            fraud_count=int((y_lab == 1).sum()),
            split_strategy="Stratified 70% Train / 15% Validation / 15% Test",
            smote_applied_on_train_only=smote_applied,
            artifact_path=_save_artifact(m_type, {"model": estimator, "version": version_tag, "features": FEATURE_COLUMNS}),
            feature_names=FEATURE_COLUMNS,
            trained_by=trained_by,
        )

        feat_imp = sorted(
            [{"feature": f, "importance": round(float(v), 4)} for f, v in zip(FEATURE_COLUMNS, feat_imp_arr)],
            key=lambda x: x["importance"],
            reverse=True,
        )
        shap_summary = []
        if shap_vals_sample is not None:
            mean_abs = np.mean(np.abs(shap_vals_sample), axis=0)
            shap_summary = sorted(
                [{"feature": f, "mean_abs_shap": round(float(v), 4)} for f, v in zip(FEATURE_COLUMNS, mean_abs)],
                key=lambda x: x["mean_abs_shap"],
                reverse=True,
            )

        split_payloads = [
            (ModelEvaluationResult.SPLIT_TRAIN, X_train_raw, y_train),
            (ModelEvaluationResult.SPLIT_VAL, X_val, y_val),
            (ModelEvaluationResult.SPLIT_TEST, X_test, y_test),
        ]
        saved_splits = {}
        for split_name, X_sp, y_sp in split_payloads:
            prob = estimator.predict_proba(X_sp)[:, 1]
            pred = (prob >= 0.5).astype(int)
            m = _compute_metrics(y_sp, pred, prob)
            ModelEvaluationResult.objects.create(
                training_run=run,
                model_type=m_type,
                split_type=split_name,
                feature_importance=feat_imp if split_name == ModelEvaluationResult.SPLIT_TEST else [],
                shap_summary=shap_summary if split_name == ModelEvaluationResult.SPLIT_TEST else [],
                **m,
            )
            saved_splits[split_name] = m
        return {"status": "COMPLETED", "run_id": str(run.id), "splits": saved_splits, "feature_importance": feat_imp}

    # Random Forest
    if ModelConfiguration.MODEL_RANDOM_FOREST in requested:
        hp = cfg_rf.hyperparameters if cfg_rf else {}
        rf = RandomForestClassifier(
            n_estimators=int(hp.get("n_estimators", 180)),
            max_depth=hp.get("max_depth", 10),
            class_weight="balanced",
            random_state=42,
            n_jobs=-1,
        )
        rf.fit(X_train, y_train_fit)
        shap_rf = None
        try:
            explainer = shap.TreeExplainer(rf)
            sv = explainer.shap_values(X_test[: min(100, len(X_test))])
            if isinstance(sv, list):
                shap_rf = sv[1]
            elif getattr(sv, "ndim", 0) == 3:
                shap_rf = sv[:, :, 1]
            else:
                shap_rf = sv
        except Exception:
            shap_rf = None
        results["RANDOM_FOREST"] = _run_supervised(
            ModelConfiguration.MODEL_RANDOM_FOREST, rf, rf.feature_importances_, shap_rf
        )

    # XGBoost
    if ModelConfiguration.MODEL_XGBOOST in requested:
        cfg_xgb = ModelConfiguration.objects.filter(model_type=ModelConfiguration.MODEL_XGBOOST).first()
        hp = cfg_xgb.hyperparameters if cfg_xgb else {}
        neg_cnt = max(1, int((y_train_fit == 0).sum()))
        pos_cnt = max(1, int((y_train_fit == 1).sum()))
        xgb_clf = xgb.XGBClassifier(
            n_estimators=int(hp.get("n_estimators", 180)),
            max_depth=int(hp.get("max_depth", 5)),
            learning_rate=float(hp.get("learning_rate", 0.08)),
            scale_pos_weight=round(neg_cnt / pos_cnt, 3),
            eval_metric="logloss",
            random_state=42,
            n_jobs=-1,
        )
        xgb_clf.fit(X_train, y_train_fit)
        shap_xgb = None
        try:
            explainer = shap.TreeExplainer(xgb_clf)
            sv = explainer.shap_values(X_test[: min(100, len(X_test))])
            shap_xgb = sv[1] if isinstance(sv, list) else sv
        except Exception:
            shap_xgb = None
        results["XGBOOST"] = _run_supervised(
            ModelConfiguration.MODEL_XGBOOST, xgb_clf, xgb_clf.feature_importances_, shap_xgb
        )

    # Evaluate Rule-Based & Combined Ensemble on the exact same held-out Test split!
    rule_probs = []
    combined_probs = []
    for idx in idx_test:
        tx_obj = tx_lab[idx]
        feats = df_lab.iloc[idx].to_dict()
        r_score, _, _ = evaluate_rules(tx_obj, tx_obj.customer, feats)
        rule_probs.append(r_score / 100.0)
        rf_p = float(results["RANDOM_FOREST"]["splits"]["TEST"] and _load_artifact(ModelConfiguration.MODEL_RANDOM_FOREST)["model"].predict_proba(df_lab.iloc[[idx]].values)[0, 1]) if "RANDOM_FOREST" in results else None
        xgb_p = float(_load_artifact(ModelConfiguration.MODEL_XGBOOST)["model"].predict_proba(df_lab.iloc[[idx]].values)[0, 1]) if "XGBOOST" in results else None
        # Compute combined score on test sample
        iso_art = _load_artifact(ModelConfiguration.MODEL_ISOLATION_FOREST)
        iso_s = 0.0
        if iso_art:
            raw = -iso_art["model"].decision_function(iso_art["scaler"].transform(df_lab.iloc[[idx]].values))[0]
            iso_s = float(np.clip((raw - iso_art["min_score"]) / max(iso_art["max_score"] - iso_art["min_score"], 1e-6), 0.0, 1.0)) * 100.0
        comp_score, _ = aggregate_risk_score(
            rule_score=r_score,
            iso_score=iso_s,
            rf_prob=rf_p,
            xgb_prob=xgb_p,
        )
        combined_probs.append(comp_score / 100.0)

    rule_probs_arr = np.array(rule_probs)
    rule_preds = (rule_probs_arr >= 0.5).astype(int)
    rule_run = ModelTrainingRun.objects.create(
        model_type="RULE_ENGINE",
        model_version=version_tag,
        status=ModelTrainingRun.STATUS_COMPLETED,
        dataset_size=len(df_all),
        labeled_count=len(df_lab),
        fraud_count=int((y_lab == 1).sum()),
        split_strategy="Evaluated on Held-Out 15% Test Set",
        feature_names=FEATURE_COLUMNS,
        trained_by=trained_by,
    )
    rule_metrics = _compute_metrics(y_test, rule_preds, rule_probs_arr)
    ModelEvaluationResult.objects.create(
        training_run=rule_run,
        model_type="RULE_ENGINE",
        split_type=ModelEvaluationResult.SPLIT_TEST,
        **rule_metrics,
    )

    comb_probs_arr = np.array(combined_probs)
    comb_preds = (comb_probs_arr >= 0.5).astype(int)
    comb_run = ModelTrainingRun.objects.create(
        model_type=ModelConfiguration.MODEL_COMBINED,
        model_version=version_tag,
        status=ModelTrainingRun.STATUS_COMPLETED,
        dataset_size=len(df_all),
        labeled_count=len(df_lab),
        fraud_count=int((y_lab == 1).sum()),
        split_strategy="Calibrated Weighted + Max-Signal Boost on Held-Out 15% Test Set",
        feature_names=FEATURE_COLUMNS,
        trained_by=trained_by,
    )
    comb_metrics = _compute_metrics(y_test, comb_preds, comb_probs_arr)
    ModelEvaluationResult.objects.create(
        training_run=comb_run,
        model_type=ModelConfiguration.MODEL_COMBINED,
        split_type=ModelEvaluationResult.SPLIT_TEST,
        **comb_metrics,
    )
    results["RULE_ENGINE"] = {"status": "COMPLETED", "metrics": rule_metrics}
    results["COMBINED_ENSEMBLE"] = {"status": "COMPLETED", "metrics": comb_metrics}

    if trained_by:
        create_notification(
            recipient=trained_by,
            category="MODEL_TRAINING",
            title=f"ML Model Training Completed ({version_tag})",
            message=f"Evaluated on {len(df_lab)} labeled transactions with stratified 70/15/15 split.",
            severity="INFO",
            link="/data-science/analytics",
        )
    return results


def aggregate_risk_score(
    *,
    rule_score: float,
    iso_score: float | None,
    rf_prob: float | None,
    xgb_prob: float | None,
) -> tuple[float, str]:
    """
    Documented risk aggregation:
    1. Re-normalizes configured weights across active & trained detectors.
    2. Computes weighted consensus score.
    3. Applies max-signal boost (0.70 * consensus + 0.30 * max_signal) when any detector >= 65
       so strong fraud signals are not masked by neutral scores in other detectors.
    """
    cfg = ModelConfiguration.objects.filter(model_type=ModelConfiguration.MODEL_COMBINED).first()
    default_weights = {
        "rule_engine": 0.30,
        "isolation_forest": 0.20,
        "random_forest": 0.25,
        "xgboost": 0.25,
    }
    weights = (cfg.aggregation_weights if cfg and cfg.aggregation_weights else default_weights)

    components = [("rule_engine", float(rule_score), float(weights.get("rule_engine", 0.30)))]
    if iso_score is not None:
        components.append(("isolation_forest", float(iso_score), float(weights.get("isolation_forest", 0.20))))
    if rf_prob is not None:
        components.append(("random_forest", float(rf_prob) * 100.0, float(weights.get("random_forest", 0.25))))
    if xgb_prob is not None:
        components.append(("xgboost", float(xgb_prob) * 100.0, float(weights.get("xgboost", 0.25))))

    total_w = sum(w for _, _, w in components) or 1.0
    weighted_consensus = sum(score * w for _, score, w in components) / total_w
    max_signal = max(score for _, score, _ in components)

    if max_signal >= 65.0:
        final_score = 0.70 * weighted_consensus + 0.30 * max_signal
    else:
        final_score = weighted_consensus

    method = cfg.aggregation_method if cfg else "CALIBRATED_WEIGHTED_MAX_BOOST"
    return round(min(max(final_score, 0.0), 100.0), 2), method


def classify_risk_level(score: float, institution=None) -> str:
    med = institution.risk_threshold_medium if institution else 30
    high = institution.risk_threshold_high if institution else 60
    crit = institution.risk_threshold_critical if institution else 80
    if score >= crit:
        return Transaction.RISK_CRITICAL
    if score >= high:
        return Transaction.RISK_HIGH
    if score >= med:
        return Transaction.RISK_MEDIUM
    return Transaction.RISK_LOW


def score_transaction(tx: Transaction, *, create_alert_if_needed: bool = True) -> FraudRiskAssessment:
    """
    Runs Rule Engine + active ML models on a single Transaction, computes explainable risk score,
    persists FraudRiskAssessment, updates Transaction risk fields, and creates FraudAlert if >= medium/high.
    """
    customer = tx.customer
    features = extract_feature_vector(tx, customer)
    rule_score, triggered_rules, indicators = evaluate_rules(tx, customer, features)

    X_vec = np.array([[features[col] for col in FEATURE_COLUMNS]], dtype=float)

    # Active configs
    active_map = {
        m.model_type: m.is_active
        for m in ModelConfiguration.objects.all()
    }

    iso_score = None
    iso_anomaly = False
    iso_art = _load_artifact(ModelConfiguration.MODEL_ISOLATION_FOREST) if active_map.get(ModelConfiguration.MODEL_ISOLATION_FOREST, True) else None
    if iso_art:
        X_scaled = iso_art["scaler"].transform(X_vec)
        raw = float(-iso_art["model"].decision_function(X_scaled)[0])
        iso_anomaly = bool(iso_art["model"].predict(X_scaled)[0] == -1)
        norm = (raw - iso_art["min_score"]) / max(iso_art["max_score"] - iso_art["min_score"], 1e-6)
        iso_score = round(float(np.clip(norm, 0.0, 1.0)) * 100.0, 2)
        if iso_anomaly:
            indicators.append(f"Isolation Forest flagged behavioral anomaly (score {iso_score:.1f}/100)")

    rf_prob = None
    rf_art = _load_artifact(ModelConfiguration.MODEL_RANDOM_FOREST) if active_map.get(ModelConfiguration.MODEL_RANDOM_FOREST, True) else None
    if rf_art:
        rf_prob = round(float(rf_art["model"].predict_proba(X_vec)[0, 1]), 4)
        if rf_prob >= 0.55:
            indicators.append(f"Random Forest fraud probability {rf_prob * 100:.1f}%")

    xgb_prob = None
    xgb_art = _load_artifact(ModelConfiguration.MODEL_XGBOOST) if active_map.get(ModelConfiguration.MODEL_XGBOOST, True) else None
    shap_contributions = []
    if xgb_art:
        xgb_prob = round(float(xgb_art["model"].predict_proba(X_vec)[0, 1]), 4)
        if xgb_prob >= 0.55:
            indicators.append(f"XGBoost fraud probability {xgb_prob * 100:.1f}%")
        try:
            explainer = shap.TreeExplainer(xgb_art["model"])
            sv = explainer.shap_values(X_vec)
            vals = sv[1][0] if isinstance(sv, list) else sv[0]
            pairs = sorted(
                [{"feature": col, "value": round(float(features[col]), 3), "shap_impact": round(float(v), 4)} for col, v in zip(FEATURE_COLUMNS, vals)],
                key=lambda x: abs(x["shap_impact"]),
                reverse=True,
            )[:6]
            shap_contributions = pairs
        except Exception:
            shap_contributions = []

    overall_score, agg_method = aggregate_risk_score(
        rule_score=rule_score,
        iso_score=iso_score,
        rf_prob=rf_prob,
        xgb_prob=xgb_prob,
    )
    risk_level = classify_risk_level(overall_score, tx.institution)

    if not indicators:
        indicators.append("Transaction aligns with established customer baseline behavior.")

    explanation_parts = [
        f"Overall Risk Score: {overall_score:.1f}/100 ({risk_level}) via {agg_method}.",
        f"Detectors — Rules: {rule_score:.1f}/100"
        + (f", Isolation Forest: {iso_score:.1f}/100" if iso_score is not None else "")
        + (f", Random Forest: {rf_prob * 100:.1f}%" if rf_prob is not None else "")
        + (f", XGBoost: {xgb_prob * 100:.1f}%" if xgb_prob is not None else "")
        + ".",
        "Key Indicators: " + "; ".join(indicators[:5]),
    ]

    model_version = (xgb_art or rf_art or iso_art or {}).get("version", "rules-v1")

    with db_transaction.atomic():
        assessment, _ = FraudRiskAssessment.objects.update_or_create(
            transaction=tx,
            defaults={
                "overall_score": overall_score,
                "risk_classification": risk_level,
                "rule_score": rule_score,
                "isolation_forest_score": iso_score or 0.0,
                "isolation_forest_is_anomaly": iso_anomaly,
                "random_forest_prob": rf_prob,
                "xgboost_prob": xgb_prob,
                "aggregation_method": agg_method,
                "triggered_rules": triggered_rules,
                "suspicious_indicators": indicators,
                "shap_contributions": shap_contributions,
                "explanation_text": " ".join(explanation_parts),
                "model_version": model_version,
            },
        )

        tx.fraud_risk_score = overall_score
        tx.risk_level = risk_level
        if risk_level in (Transaction.RISK_HIGH, Transaction.RISK_CRITICAL):
            tx.fraud_classification = Transaction.CLASS_SUSPICIOUS
            if tx.status == Transaction.STATUS_COMPLETED:
                tx.status = Transaction.STATUS_FLAGGED
        elif risk_level == Transaction.RISK_MEDIUM:
            tx.fraud_classification = Transaction.CLASS_SUSPICIOUS
        else:
            tx.fraud_classification = Transaction.CLASS_LEGITIMATE
        tx.save(update_fields=["fraud_risk_score", "risk_level", "fraud_classification", "status", "updated_at"])

        if create_alert_if_needed and risk_level in (Transaction.RISK_MEDIUM, Transaction.RISK_HIGH, Transaction.RISK_CRITICAL):
            alert_code = f"ALT-{str(tx.id)[:8].upper()}"
            rec_action = "BLOCK_AND_ESCALATE" if risk_level == Transaction.RISK_CRITICAL else ("INVESTIGATE" if risk_level == Transaction.RISK_HIGH else "MONITOR_REVIEW")
            alert, created = FraudAlert.objects.update_or_create(
                transaction=tx,
                defaults={
                    "alert_code": alert_code,
                    "institution": tx.institution,
                    "customer": customer,
                    "risk_assessment": assessment,
                    "risk_score": overall_score,
                    "severity": risk_level,
                    "detection_reason": "; ".join(indicators[:4]),
                    "recommended_action": rec_action,
                },
            )
            if created and risk_level == Transaction.RISK_CRITICAL:
                create_notification(
                    institution=tx.institution,
                    roles=["FRAUD_ANALYST", "INSTITUTION_ADMIN"],
                    category="CRITICAL_ALERT",
                    severity="CRITICAL",
                    title=f"Critical Fraud Alert {alert.alert_code} (Score {overall_score:.0f})",
                    message=f"Transaction {tx.transaction_id} for customer {customer.customer_id} (₹{float(tx.amount):,.2f}) flagged: {indicators[0]}",
                    link=f"/alerts?highlight={alert.id}",
                )

    return assessment

# O(N) customer pre-grouping eliminates N+1 DB velocity queries
