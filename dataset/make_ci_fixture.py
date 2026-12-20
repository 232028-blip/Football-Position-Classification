"""Generate fictional player histories for CI only. Never use for research claims."""
import ast
import csv
import random
from pathlib import Path

root = Path(__file__).resolve().parents[1]
tree = ast.parse((root / 'ml-service/football_position_classification.py').read_text())
features = next(ast.literal_eval(node.value) for node in tree.body
                if isinstance(node, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == 'FEATURES' for t in node.targets))
rng = random.Random(42)
out = root / 'dataset/ci/FIFA_Male_Players_2015_2023.csv'
out.parent.mkdir(parents=True, exist_ok=True)
columns = list(dict.fromkeys(['player_id','short_name','fifa_version','fifa_update','fifa_update_date',
                              'player_positions','overall','potential',*features]))
with out.open('w', newline='') as handle:
    writer = csv.DictWriter(handle, fieldnames=columns)
    writer.writeheader()
    # Distinct skill/potential bands teach the two models predictable fixture patterns.
    for role_idx, role in enumerate(('GK', 'CB', 'CM', 'ST')):
        for outcome in range(4):
            for n in range(24):
                player = 1000 + role_idx * 1000 + outcome * 100 + n
                for edition in range(15, 24):
                    if outcome == 0 and edition % 2:
                        continue
                    overall = [60, 92 - 4*(edition-15), 68, 45+4*(edition-15)][outcome]
                    row = {feature: rng.randint(30, 90) for feature in features}
                    row.update(player_id=player, short_name=f'Fixture {player}',
                               fifa_version=edition, fifa_update=1, fifa_update_date=f'20{edition}-09-01',
                               player_positions=role, overall=overall, potential=[35,50,75,96][outcome],
                               age=[37,31,25,18][outcome], height_cm=165+role_idx*8,
                               weight_kg=60+role_idx*7, weak_foot=3, skill_moves=3,
                               international_reputation=2)
                    writer.writerow(row)
print(f'Synthetic CI fixture generated: {out.name}; not the research CSV')
