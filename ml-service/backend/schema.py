from pathlib import Path
import os
ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = Path(os.getenv("MODEL_DIR", ROOT / "backend/models")) / "forecast.joblib"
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
