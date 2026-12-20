import numpy as np
import pandas as pd
from flask import Flask

from backend.forecast import CURRENT, forecast, rank_factors
from backend.train_forecast import prepare_snapshots


def test_labels_use_adjacent_editions_and_keep_earliest_snapshot():
    rows = [
        (1, 20, 1, "2019-09-05", 70),
        (1, 20, 2, "2020-02-01", 75),
        (1, 21, 1, "2020-09-05", 73),
        (1, 22, 1, "2021-09-05", 70),
        (2, 20, 1, "2019-09-05", 61),
        (2, 22, 1, "2021-09-05", 66),
    ]
    raw = pd.DataFrame(rows, columns=[
        "player_id", "fifa_version", "fifa_update", "fifa_update_date", "overall"
    ])
    raw = raw.assign(short_name="Player", player_positions="CB, RB")
    for feature in set(CURRENT) - {"overall"}:
        raw[feature] = 50
    snapshots = prepare_snapshots(raw).set_index(["player_id", "fifa_version"])
    assert snapshots.loc[(1, 20), "overall"] == 70
    assert snapshots.loc[(1, 20), "outcome"] == "Rise"
    assert snapshots.loc[(1, 21), "outcome"] == "Fall"
    assert snapshots.loc[(1, 21), "previous_change"] == 3
    assert snapshots.loc[(2, 20), "outcome"] == "No record"
    assert np.isnan(snapshots.loc[(2, 22), "previous_overall"])
    assert not snapshots.loc[(2, 22), "eligible"]


def test_explanation_ranks_least_by_absolute_contribution():
    result = rank_factors(["strong negative", "weak negative", "zero", "positive"],
                          [-0.3, -0.01, 0, 0.2])
    assert result["most"][0]["feature"] == "strong negative"
    assert result["least"][0]["feature"] == "zero"
    assert result["least"][1]["feature"] == "weak negative"
    assert result["supporting"][0]["feature"] == "positive"


def test_api_reports_missing_local_artifact(monkeypatch, tmp_path):
    monkeypatch.setattr("backend.forecast.MODEL_PATH", tmp_path / "missing.joblib")
    app = Flask(__name__)
    app.register_blueprint(forecast)
    response = app.test_client().get("/forecast/players?q=player")
    assert response.status_code == 503
