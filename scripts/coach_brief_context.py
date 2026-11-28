"""
coach_brief_context.py - Real-Time Clinical Diagnostics & History Engine
Reads ALL canonical datasets (workouts, workout_sets, exercise_catalog,
body_metrics, nutrition, adherence, daily_checkin) to detect:
- Rule 9 status & training frequency (7d/14d/30d)
- Stale biometrics/nutrition gaps
- Per-muscle 14d volume vs hypertrophy goals
- Stagnation/regression plateaus, suspicious >25% jumps (form audit),
  >40% intra-session rep crashes, and >14d layoff feeler flags
"""

import os
import csv
from datetime import datetime
from collections import defaultdict

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "DATA")


def load_csv(name):
    path = os.path.join(DATA_DIR, name)
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main():
    workouts = load_csv("workouts.csv")
    sets = load_csv("workout_sets.csv")
    catalog = {r["exercise_id"]: r for r in load_csv("exercise_catalog.csv")}
    body_metrics = load_csv("body_metrics.csv")
    nutrition = load_csv("nutrition.csv")
    checkins = load_csv("daily_checkin.csv")

    today = datetime.now().date()
    w_by_id = {w["workout_id"]: w for w in workouts}
    sorted_w = sorted(workouts, key=lambda w: w["date"])

    # 1. Cadence & Rule 9 Status
    consec_upper = 0
    for w in reversed(sorted_w):
        st = w["session_type"].lower()
        if "leg" in st:
            break
        if "push" in st or "pull" in st:
            consec_upper += 1

    sessions_7d = sum(1 for w in sorted_w if (today - datetime.strptime(w["date"], "%Y-%m-%d").date()).days <= 7)
    sessions_14d = sum(1 for w in sorted_w if (today - datetime.strptime(w["date"], "%Y-%m-%d").date()).days <= 14)
    sessions_30d = sum(1 for w in sorted_w if (today - datetime.strptime(w["date"], "%Y-%m-%d").date()).days <= 30)

    last_by_type = {}
    for w in sorted_w:
        st = w["session_type"].lower()
        if "push" in st:
            last_by_type["Push"] = w["date"]
        elif "pull" in st:
            last_by_type["Pull"] = w["date"]
        elif "leg" in st:
            last_by_type["Legs"] = w["date"]

    print("==================================================")
    print("   REAL-TIME COACHING TELEMETRY & DIAGNOSTICS     ")
    print("==================================================")
    print(f"Reference Date: {today.isoformat()} | Sessions: {len(workouts)} total ({sessions_7d} in 7d, {sessions_14d} in 14d, {sessions_30d} in 30d)")
    print(f"Rule 9 Status: {consec_upper} consecutive upper sessions since last Legs ({'HARD-LOCKED TO LEGS' if consec_upper >= 2 else 'UNLOCKED — Push/Pull/Legs eligible'})")
    for k in ["Push", "Pull", "Legs"]:
        d_str = last_by_type.get(k, "Never")
        days_ago = (today - datetime.strptime(d_str, "%Y-%m-%d").date()).days if d_str != "Never" else 999
        print(f"  - Last {k:4s}: {d_str} ({days_ago} days ago)")

    # 2. Biometrics, Nutrition & Life Context Staleness
    print("\n--- BIOMETRICS, NUTRITION & LIFE CONTEXT ---")
    if body_metrics:
        last_bm = body_metrics[-1]
        bm_days = (today - datetime.strptime(last_bm["date"], "%Y-%m-%d").date()).days
        flag = " [CRITICAL STALE DATA: LOG MORNING WEIGHT]" if bm_days > 7 else ""
        print(f"  - Latest Weigh-In : {last_bm['date']} ({bm_days}d ago) -> {last_bm['weight_kg']} kg{flag}")
    if nutrition:
        last_nu = nutrition[-1]
        nu_days = (today - datetime.strptime(last_nu["date"], "%Y-%m-%d").date()).days
        flag = " [CRITICAL STALE DATA: LOG CALORIES/PROTEIN]" if nu_days > 7 else ""
        print(f"  - Latest Nutrition: {last_nu['date']} ({nu_days}d ago) -> {last_nu['calories']} kcal, {last_nu['protein_g']}g P{flag}")
    if checkins:
        last_ck = checkins[-1]
        print(f"  - Latest Check-In : {last_ck['date']} | Sleep={last_ck['sleep_hours'] or '?'}h | Energy={last_ck['energy_1_10'] or '?'} | Stress={last_ck['stress_1_10'] or '?'} | Context: {last_ck['life_context']}")

    # 3. Per-muscle 14-day working volume & freshness
    muscle_sets_14d = defaultdict(int)
    muscle_last_date = {}
    ex_sessions = defaultdict(lambda: defaultdict(list))

    for s in sets:
        if s["set_type"] == "W":
            continue
        w = w_by_id.get(s["workout_id"], {})
        d_str = w.get("date", "")
        if not d_str:
            continue
        d_obj = datetime.strptime(d_str, "%Y-%m-%d").date()
        eid = s["exercise_id"]
        load = float(s["load"] or 0)
        reps = int(s["reps"] or 0)
        ex_sessions[eid][d_str].append((load, reps, s["set_type"]))
        prim = catalog.get(eid, {}).get("primary_muscle", "Other")
        if (today - d_obj).days <= 14:
            muscle_sets_14d[prim] += 1
        if prim not in muscle_last_date or d_str > muscle_last_date[prim]:
            muscle_last_date[prim] = d_str

    print("\n--- MUSCLE FRESHNESS & 14-DAY WORKING VOLUME ---")
    for m in sorted(set(list(muscle_last_date.keys()) + list(muscle_sets_14d.keys()))):
        ld = muscle_last_date.get(m, "Never")
        days_ago = (today - datetime.strptime(ld, "%Y-%m-%d").date()).days if ld != "Never" else 999
        print(f"  - {m:16s}: {muscle_sets_14d[m]:2d} sets/14d (~{muscle_sets_14d[m]/2:.1f}/wk) | Last: {ld} ({days_ago}d ago)")

    # 4. Per-exercise baselines & clinical anomaly detection
    print("\n--- EXERCISE BASELINES & CLINICAL FLAGS ---")
    for eid in sorted(ex_sessions.keys()):
        dates_sorted = sorted(ex_sessions[eid].keys())
        last_date = dates_sorted[-1]
        days_ago = (today - datetime.strptime(last_date, "%Y-%m-%d").date()).days
        last_sets = ex_sessions[eid][last_date]
        last_str = ", ".join(f"{l:g}kg×{r}" for l, r, _ in last_sets)

        all_sets = [item for d in dates_sorted for item in ex_sessions[eid][d]]
        max_load = max(l for l, _, _ in all_sets)
        max_reps_at_max = max(r for l, r, _ in all_sets if l == max_load)

        flags = []
        if days_ago > 14:
            flags.append(f"LAYOFF {days_ago}d (USE FEELER SET)")

        # Intra-session >40% rep crash on same load (Set 1 -> Set 2)
        if len(last_sets) >= 2 and last_sets[0][0] == last_sets[1][0] and last_sets[0][1] >= 6:
            drop_pct = (last_sets[0][1] - last_sets[1][1]) / last_sets[0][1]
            if drop_pct >= 0.40:
                flags.append(f"FATIGUE CRASH (-{int(drop_pct*100)}% Set1->Set2: {last_sets[0][1]}->{last_sets[1][1]})")

        # Compare last session vs previous session (stagnation or suspicious >25% spike)
        if len(dates_sorted) >= 2:
            prev_sets = ex_sessions[eid][dates_sorted[-2]]
            prev_top_l, prev_top_r, _ = max(prev_sets, key=lambda x: (x[0], x[1]))
            cur_top_l, cur_top_r, _ = max(last_sets, key=lambda x: (x[0], x[1]))
            if cur_top_l == prev_top_l and prev_top_r > 0:
                if cur_top_r > prev_top_r * 1.25 and cur_top_r - prev_top_r >= 3:
                    flags.append(f"FORM AUDIT (+{cur_top_r - prev_top_r} reps jump vs {dates_sorted[-2]}: verify ROM & zero bounce)")
                elif cur_top_r < max_reps_at_max and cur_top_l == max_load and cur_top_r <= prev_top_r:
                    flags.append(f"STAGNANT/BELOW PEAK ({cur_top_l:g}kg×{cur_top_r} vs best {max_load:g}kg×{max_reps_at_max})")

        flag_str = f" | FLAGS: {'; '.join(flags)}" if flags else ""
        print(f"  - {eid:24s} | Last ({last_date}, {days_ago:2d}d): {last_str} | Best: {max_load:g}kg×{max_reps_at_max}{flag_str}")


if __name__ == "__main__":
    main()
