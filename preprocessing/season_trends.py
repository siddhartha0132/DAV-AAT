import os
import csv
import sys
from collections import defaultdict
import pandas as pd

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from preprocessing.aggregate_data import TEAM_MAPPING


def extract_season_trends(cricsheet_dir="dataset/cricsheet", output_path="dataset/season_trends.csv"):
    """Aggregate match ball-by-ball Cricsheet CSVs into Season x Team time-series metrics."""
    if not os.path.exists(cricsheet_dir):
        raise FileNotFoundError(f"Cricsheet directory not found at '{cricsheet_dir}'")

    files = sorted(f for f in os.listdir(cricsheet_dir) if f.endswith(".csv"))
    stats = defaultdict(lambda: {
        "matches": set(),
        "runs": 0,
        "balls_faced": 0,
        "dot_balls": 0,
        "dismissals": 0,
    })

    for fname in files:
        match_id = os.path.splitext(fname)[0]
        path = os.path.join(cricsheet_dir, fname)
        season_year = None

        with open(path, "r", encoding="utf-8") as csvfile:
            reader = csv.reader(csvfile)
            for row in reader:
                if not row:
                    continue
                if row[0] == "info":
                    if len(row) >= 3 and row[1] == "date":
                        try:
                            season_year = int(row[2].split("/")[0])
                        except (ValueError, IndexError):
                            pass
                    elif len(row) >= 3 and row[1] == "season" and season_year is None:
                        digits = "".join(ch for ch in row[2][:4] if ch.isdigit())
                        if len(digits) == 4:
                            season_year = int(digits)
                elif row[0] == "ball":
                    if season_year is None:
                        continue
                    if len(row) < 16:
                        row = row + [""] * (16 - len(row))

                    batting_team = TEAM_MAPPING.get(row[3], row[3])
                    try:
                        runs_off_bat = int(row[7])
                    except ValueError:
                        runs_off_bat = 0

                    wides = row[9]
                    dismissed_player = row[15]
                    is_wide = wides != "" and wides != "0"

                    key = (season_year, batting_team)
                    stats[key]["matches"].add(match_id)
                    stats[key]["runs"] += runs_off_bat
                    if not is_wide:
                        stats[key]["balls_faced"] += 1
                        if runs_off_bat == 0:
                            stats[key]["dot_balls"] += 1
                    if dismissed_player:
                        stats[key]["dismissals"] += 1

    records = []
    for (season, team), val in sorted(stats.items()):
        balls = val["balls_faced"]
        runs = val["runs"]
        dots = val["dot_balls"]
        records.append({
            "Season": season,
            "Team": team,
            "Matches": len(val["matches"]),
            "Runs": runs,
            "Balls_Faced": balls,
            "Dot_Balls": dots,
            "Dismissals": val["dismissals"],
            "Strike_Rate": round((runs / balls) * 100, 2) if balls > 0 else 0.0,
            "Dot_Ball_Percentage": round((dots / balls) * 100, 2) if balls > 0 else 0.0,
            "Trees_Planted": dots * 19,
        })

    df = pd.DataFrame(records)
    df.to_csv(output_path, index=False)
    print(f"✔ Season trends saved to '{output_path}' ({len(df)} Season-Team rows, seasons {df['Season'].min()}–{df['Season'].max()})")
    return df


if __name__ == "__main__":
    extract_season_trends()
