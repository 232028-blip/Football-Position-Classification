"""Train and evaluate the two-stage next-edition forecast on the local FIFA CSV."""
import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import (average_precision_score, balanced_accuracy_score,
                             classification_report, confusion_matrix, f1_score, roc_auc_score)
from sklearn.pipeline import make_pipeline

from utils import get_position_group
from .schema import COLUMNS, CURRENT, FEATURES, HISTORY, MODEL_PATH, OUTCOMES, POSITION_GROUPS, ROOT

THRESHOLD = 3
CHANGE = OUTCOMES[1:]
SEED = 232028


def prepare_snapshots(raw, threshold=THRESHOLD):
    keys = ["player_id", "fifa_version"]
    source = raw.dropna(subset=[*keys, "overall"]).sort_values(
        ["fifa_update_date", "fifa_update"], kind="stable", na_position="last"
    ).drop_duplicates(keys)
    source = source.sort_values(keys).copy()
    source["short_name"] = source["short_name"].fillna("Unknown player")
    source["long_name"] = source.get("long_name", source["short_name"]).fillna(source["short_name"])
    primary = source["player_positions"].str.split(",").str[0]
    source["position_group"] = primary.map(get_position_group).fillna("Unknown")
    for group in POSITION_GROUPS:
        source["position_" + group.lower()] = source["position_group"].eq(group).astype(int)

    ratings = source.set_index(keys)["overall"]

    def overall_at(offset):
        index = pd.MultiIndex.from_arrays([source["player_id"], source["fifa_version"] + offset])
        return ratings.reindex(index).to_numpy()

    source["previous_overall"] = overall_at(-1)
    source["previous_change"] = source["overall"] - source["previous_overall"]
    source["has_history"] = source["previous_overall"].notna().astype(int)
    next_overall = overall_at(1)
    source["available"] = np.isfinite(next_overall)
    delta = next_overall - source["overall"]
    source["outcome"] = np.select(
        [~source["available"], delta <= -threshold, delta >= threshold],
        ["No record", "Fall", "Rise"],
        default="Similar",
    )
    editions_with_targets = set(source["fifa_version"].unique()) - {source["fifa_version"].max()}
    source["eligible"] = source["fifa_version"].map(
        lambda edition: edition in editions_with_targets and edition + 1 in ratings.index.levels[1]
    )
    return source


def classifier():
    return make_pipeline(
        SimpleImputer(strategy="median", keep_empty_features=True),
        RandomForestClassifier(n_estimators=100, max_depth=12, min_samples_leaf=12,
                               class_weight="balanced_subsample", random_state=SEED, n_jobs=4),
    )


def fit_two_stage(train, features):
    rated = train[train["available"]]
    return (
        classifier().fit(train[features], train["available"]),
        classifier().fit(rated[features], rated["outcome"]),
    )


def predict_two_stage(records, features, models):
    availability, change = models
    present = availability.predict(records[features])
    direction = change.predict(records[features])
    return np.where(present, direction, "No record")


def metrics(actual, predicted, labels):
    return {
        "rows": len(actual),
        "macro_f1": f1_score(actual, predicted, labels=labels, average="macro", zero_division=0),
        "balanced_accuracy": balanced_accuracy_score(actual, predicted),
        "confusion_matrix": confusion_matrix(actual, predicted, labels=labels).tolist(),
        "labels": list(labels),
        "per_class": classification_report(
            actual, predicted, labels=labels, output_dict=True, zero_division=0
        ),
    }


def bootstrap_gain(actual, forecast, direct, repeats=300):
    # FIFA 22 contributes one held-out row per player after deduplication.
    assert actual.index.is_unique
    rng = np.random.default_rng(SEED)
    actual = actual.to_numpy()
    sample = np.empty(repeats)
    for i in range(repeats):
        indices = rng.integers(0, len(actual), size=len(actual))
        sample[i] = (
            f1_score(actual[indices], forecast[indices], labels=OUTCOMES, average="macro")
            - f1_score(actual[indices], direct[indices], labels=OUTCOMES, average="macro")
        )
    return np.quantile(sample, [0.025, 0.975]).tolist()


def fit_and_evaluate(train, validation, test, features, threshold):
    models = fit_two_stage(train, features)
    available, change = models
    test_rated = test[test["available"]]
    actual = test["outcome"]
    predicted = predict_two_stage(test, features, models)
    current_only = [name for name in features if name not in HISTORY]
    no_history = predict_two_stage(test, current_only, fit_two_stage(train, current_only))
    direct = classifier().fit(train[features], train["outcome"]).predict(test[features])
    minimal = ["age", "overall"]
    age_rating = classifier().fit(train[minimal], train["outcome"]).predict(test[minimal])
    prior_change = np.select(
        [test["previous_change"] <= -threshold, test["previous_change"] >= threshold],
        ["Fall", "Rise"],
        default="Similar",
    )
    available_scores = available.predict_proba(test[features])[:, 1]
    stage1 = metrics(test["available"], available.predict(test[features]), (False, True))
    stage1["roc_auc"] = roc_auc_score(test["available"], available_scores)
    stage1["average_precision"] = average_precision_score(test["available"], available_scores)
    known = test["player_id"].isin(train["player_id"])
    age_band = pd.cut(test["age"], [-np.inf, 20, 25, 30, np.inf]).astype(str)

    def subgroups(groups):
        return {
            str(group): {"rows": int(mask.sum()), "macro_f1": f1_score(
                actual[mask], predicted[mask], labels=OUTCOMES, average="macro", zero_division=0
            )}
            for group in groups.unique() if (mask := groups.eq(group)).any()
        }

    report = {
        "threshold": threshold,
        "rows": {"train": len(train), "validation": len(validation), "test": len(test)},
        "train_editions": sorted(int(edition) for edition in train["fifa_version"].unique()),
        "validation_edition": 21,
        "test_edition": 22,
        "validation_end_to_end": metrics(
            validation["outcome"], predict_two_stage(validation, features, models), OUTCOMES
        ),
        "stage1_test": stage1,
        "stage2_test_on_known_records": metrics(
            test_rated["outcome"], change.predict(test_rated[features]), CHANGE
        ),
        "stage2_previous_change_rule": metrics(
            test_rated["outcome"], prior_change[test["available"]], CHANGE
        ),
        "end_to_end_test": {
            "two_stage_history": metrics(actual, predicted, OUTCOMES),
            "two_stage_current_only": metrics(actual, no_history, OUTCOMES),
            "direct_four_class": metrics(actual, direct, OUTCOMES),
            "age_and_rating": metrics(actual, age_rating, OUTCOMES),
            "majority": metrics(actual, np.repeat(train["outcome"].mode().iat[0], len(test)), OUTCOMES),
        },
        "two_stage_minus_direct_macro_f1_95_percent_bootstrap_interval": bootstrap_gain(
            test.set_index("player_id")["outcome"], predicted, direct
        ),
        "test_subgroups": {
            "seen_player": subgroups(known.map({True: "seen", False: "new"})),
            "position": subgroups(test["position_group"]),
            "age_band": subgroups(age_band),
        },
    }
    return models, report


def save_bundle(source, test, features, models):
    examples = []
    predicted = predict_two_stage(test, features, models)
    for outcome in OUTCOMES:
        matches = test[predicted == outcome].nlargest(1, "overall")
        examples.extend(int(value) for value in matches["player_id"])
    # Keep current snapshots from this retrospective study, with no future labels in the artifact.
    serving_rows = source[source["fifa_version"] <= 22][list(dict.fromkeys([*COLUMNS, "long_name", *features]))]
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    staging = MODEL_PATH.with_suffix(".tmp")
    joblib.dump({"availability": models[0], "change": models[1], "features": features,
                 "players": serving_rows, "threshold": THRESHOLD, "examples": examples}, staging, compress=3)
    staging.replace(MODEL_PATH)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ROOT / "data/FIFA_Male_Players_2015_2023.csv")
    parser.add_argument("--output", type=Path, default=ROOT / "output/forecast_metrics.json")
    parser.add_argument("--sensitivity", action="store_true",
                        help="Evaluate prespecified thresholds of two and four points on validation only.")
    args = parser.parse_args()
    raw = pd.read_csv(args.data, usecols=lambda name: name in set(COLUMNS + [
        "fifa_update_date", "fifa_update", "long_name", *CURRENT
    ]), low_memory=False)
    source = prepare_snapshots(raw)
    usable = source[source["eligible"]]
    train = usable[usable["fifa_version"] <= 20]
    validation = usable[usable["fifa_version"] == 21]
    test = usable[usable["fifa_version"] == 22]
    features = list(FEATURES)
    models, report = fit_and_evaluate(train, validation, test, features, THRESHOLD)
    _, report["without_ea_potential"] = fit_and_evaluate(
        train, validation, test, [feature for feature in features if feature != "potential"], THRESHOLD
    )
    report["dataset"] = {"source_rows": len(raw), "unique_snapshots": len(source)}
    if args.sensitivity:
        report["validation_threshold_sensitivity"] = {}
        for threshold in (2, 4):
            variant = prepare_snapshots(raw, threshold)
            prior = variant[variant["eligible"] & (variant["fifa_version"] <= 20)]
            later = variant[variant["eligible"] & (variant["fifa_version"] == 21)]
            predictions = predict_two_stage(later, features, fit_two_stage(prior, features))
            report["validation_threshold_sensitivity"][threshold] = metrics(later["outcome"], predictions, OUTCOMES)

    save_bundle(source, test, features, models)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("Forecast metrics and fitted artifact written.")
    print(json.dumps({name: values["macro_f1"] for name, values in report["end_to_end_test"].items()}, indent=2))


if __name__ == "__main__":
    main()
