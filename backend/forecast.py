"""Next-edition inference for FIFA snapshots and TreeSHAP explanations."""
from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from flask import Blueprint, jsonify, request

ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = ROOT / "backend/models/forecast.joblib"
RATINGS = (
    "attacking_finishing", "attacking_short_passing", "skill_ball_control",
    "movement_acceleration", "movement_reactions", "power_stamina",
    "power_strength", "mentality_vision", "defending_standing_tackle",
    "goalkeeping_reflexes",
)
CURRENT = ("age", "overall", "potential", "weak_foot", "skill_moves", *RATINGS)
HISTORY = ("previous_overall", "previous_change", "has_history")
POSITION_GROUPS = ("Goalkeeper", "Defender", "Midfielder", "Forward")
POSITION_FEATURES = tuple("position_" + group.lower() for group in POSITION_GROUPS)
FEATURES = (*CURRENT, *POSITION_FEATURES, *HISTORY)
OUTCOMES = ("No record", "Fall", "Similar", "Rise")
COLUMNS = ["player_id", "short_name", "fifa_version", "player_positions", "overall"]
forecast = Blueprint("forecast", __name__)


@lru_cache
def load_bundle():
    # Load only the trusted artifact produced by this project's training command.
    return joblib.load(MODEL_PATH)


@lru_cache
def explainer(stage):
    import shap

    return shap.TreeExplainer(load_bundle()[stage].steps[-1][1], feature_perturbation="tree_path_dependent")


def rounded_probabilities(model, probabilities):
    return {str(label): round(float(score), 6) for label, score in zip(model.classes_, probabilities)}


def rank_factors(features, values):
    factors = [
        {"feature": name, "contribution": round(float(value), 8)}
        for name, value in zip(features, values)
    ]
    most = sorted(factors, key=lambda item: -abs(item["contribution"]))
    strongest = most[:3]
    positive = [item for item in most if item["contribution"] > 0]
    negative = [item for item in most if item["contribution"] < 0]
    return {
        "most": strongest,
        "supporting": positive[:3],
        "opposing": negative[:3],
        "least": sorted(factors, key=lambda item: abs(item["contribution"]))[:3],
    }


def explain(bundle, stage, row, label):
    model = bundle[stage]
    index = list(model.classes_).index(label)
    classifier_input = model.steps[0][1].transform(row).astype(np.float32)
    tree = explainer(stage)
    scores = tree.shap_values(classifier_input)[0, :, index]
    return {
        "baseline": round(float(tree.expected_value[index]), 8),
        **rank_factors(bundle["features"], scores),
    }


def player_summary(row):
    return {
        "id": int(row.player_id),
        "name": str(row.short_name),
        "edition": int(row.fifa_version),
        "position": str(row.player_positions),
        "overall": int(row.overall),
    }


@forecast.get("/forecast/players")
def players():
    if not MODEL_PATH.is_file():
        return jsonify(error="Forecast model unavailable. Run the forecast training command."), 503
    bundle = load_bundle()
    query = request.args.get("q", "").strip()[:100].casefold()
    source = bundle["players"]
    if query:
        match = (source["short_name"].str.casefold().str.contains(query, regex=False)
                 | source["player_id"].astype(str).eq(query))
        source = source.loc[match]
    else:
        source = source[source["player_id"].isin(bundle["examples"])]
    source = source.sort_values(["fifa_version", "overall"], ascending=False)
    source = source.drop_duplicates("player_id") if not request.args.get("edition") else source.loc[
        source["fifa_version"].astype(str) == request.args["edition"]
    ]
    return jsonify([player_summary(row) for row in source[COLUMNS].head(20).itertuples(index=False)])


@forecast.get("/forecast/players/<int:player_id>/<int:edition>")
def predict_forecast(player_id, edition):
    if not MODEL_PATH.is_file():
        return jsonify(error="Forecast model unavailable. Run the forecast training command."), 503
    bundle = load_bundle()
    records = bundle["players"]
    player = records.loc[(records["player_id"] == player_id) & (records["fifa_version"] == edition)]
    if player.empty:
        return jsonify(error="No player snapshot for this edition."), 404

    row = player.loc[:, bundle["features"]]
    stage1 = bundle["availability"]
    availability = stage1.predict_proba(row)[0]
    record = bool(stage1.predict(row)[0])
    stage = "change" if record else "availability"
    result = {
        "player": player_summary(player[COLUMNS].iloc[0]),
        "next_edition": edition + 1,
        "record_probability": float(availability[list(stage1.classes_).index(True)]),
        "prediction": "No record",
        "threshold": bundle["threshold"],
        "probabilities": {},
        "scenarios": [],
    }
    selected = record
    if record:
        stage2 = bundle["change"]
        probabilities = stage2.predict_proba(row)[0]
        selected = stage2.classes_[int(np.argmax(probabilities))]
        result["prediction"] = selected
        result["probabilities"] = rounded_probabilities(stage2, probabilities)
        scenarios = []
        rise_index = list(stage2.classes_).index("Rise")
        scenario_rows = []
        for feature in RATINGS:
            original = float(row.iloc[0][feature])
            updated = min(original + 5, 99)
            if np.isfinite(original) and updated > original:
                scenarios.append({"feature": feature, "from": original, "to": updated})
                scenario_rows.append(row.assign(**{feature: updated}))
        if scenario_rows:
            updated_scores = stage2.predict_proba(pd.concat(scenario_rows, ignore_index=True))
            for scenario, scores in zip(scenarios, updated_scores):
                scenario["rise_probability_change"] = float(scores[rise_index] - probabilities[rise_index])
            result["scenarios"] = sorted(
                scenarios, key=lambda item: -abs(item["rise_probability_change"])
            )[:3]
    result["explanation"] = explain(bundle, stage, row, selected)
    return jsonify(result)
