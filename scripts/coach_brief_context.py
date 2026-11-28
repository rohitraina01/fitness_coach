"""
coach_brief_context.py - Real-Time Clinical Diagnostics & Concise Brief Generator
Reads ALL canonical datasets (workouts, workout_sets, exercise_catalog,
body_metrics, nutrition, adherence, daily_checkin) to:
1. Print real-time telemetry & clinical flags to stdout.
2. Generate fixed-size CONCISE_COACH_BRIEF.md (Hot Memory Layer) so coaching context
   never overflows even across 10+ months of daily logs.
"""

import os
import csv
from datetime import datetime
from collections import defaultdict

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "DATA")
BRIEF_MD = os.path.join(BASE_DIR, "CONCISE_COACH_BRIEF.md")


def load_csv(name):
    path = os.path.join(DATA_DIR, name)
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def build_brief_data():
    workouts = load_csv("workouts.csv")
    sets = load_csv("workout_sets.csv")
    catalog = {r["exercise_id"]: r for r in load_csv("exercise_catalog.csv")}
    body_metrics = load_csv("body_metrics.csv")
    nutrition = load_csv("nutrition.csv")
    checkins = load_csv("daily_checkin.csv")

    today = datetime.now().date()
    w_by_id = {w["workout_id"]: w for w in workouts}
    sorted_w = sorted(workouts, key=lambda w: w["date"])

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

    ex_rows = []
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

        if len(last_sets) >= 2 and last_sets[0][0] == last_sets[1][0] and last_sets[0][1] >= 6:
            drop_pct = (last_sets[0][1] - last_sets[1][1]) / last_sets[0][1]
            if drop_pct >= 0.40:
                flags.append(f"FATIGUE CRASH (-{int(drop_pct*100)}% Set1->Set2: {last_sets[0][1]}->{last_sets[1][1]})")

        if len(dates_sorted) >= 2:
            prev_sets = ex_sessions[eid][dates_sorted[-2]]
            prev_top_l, prev_top_r, _ = max(prev_sets, key=lambda x: (x[0], x[1]))
            cur_top_l, cur_top_r, _ = max(last_sets, key=lambda x: (x[0], x[1]))
            if cur_top_l == prev_top_l and prev_top_r > 0:
                if cur_top_r > prev_top_r * 1.25 and cur_top_r - prev_top_r >= 3:
                    flags.append(f"FORM AUDIT (+{cur_top_r - prev_top_r} reps vs {dates_sorted[-2]}: verify ROM)")
                elif cur_top_r < max_reps_at_max and cur_top_l == max_load and cur_top_r <= prev_top_r:
                    flags.append(f"STAGNANT ({cur_top_l:g}kg×{cur_top_r} vs best {max_load:g}kg×{max_reps_at_max})")

        ex_rows.append({
            "eid": eid,
            "last_date": last_date,
            "days_ago": days_ago,
            "last_str": last_str,
            "best": f"{max_load:g}kg×{max_reps_at_max}",
            "flags": flags,
        })

    return {
        "today": today,
        "workouts": sorted_w,
        "sets_count": len(sets),
        "consec_upper": consec_upper,
        "sessions_7d": sessions_7d,
        "sessions_14d": sessions_14d,
        "sessions_30d": sessions_30d,
        "last_by_type": last_by_type,
        "body_metrics": body_metrics,
        "nutrition": nutrition,
        "checkins": checkins,
        "muscle_sets_14d": muscle_sets_14d,
        "muscle_last_date": muscle_last_date,
        "ex_rows": ex_rows,
    }


def write_concise_brief():
    d = build_brief_data()
    today = d["today"]
    lines = [
        "# CONCISE COACH BRIEF (FIXED-SIZE HOT MEMORY LAYER)",
        f"*Auto-generated: {datetime.now().strftime('%Y-%m-%d %H:%M')} | Never grows unbounded; query `WORKOUT_LOGS/` or `DATA/*.csv` only for deep dives.*",
        "",
        "## 1. CADENCE & RULE 9 STATUS",
        f"- **Sessions**: {len(d['workouts'])} total | **7d**: {d['sessions_7d']} | **14d**: {d['sessions_14d']} | **30d**: {d['sessions_30d']}",
        f"- **Rule 9**: {d['consec_upper']} consecutive upper sessions since Legs ({'HARD-LOCKED TO LEGS' if d['consec_upper'] >= 2 else 'UNLOCKED'})",
    ]
    for k in ["Push", "Pull", "Legs"]:
        ds = d["last_by_type"].get(k, "Never")
        ago = (today - datetime.strptime(ds, "%Y-%m-%d").date()).days if ds != "Never" else 999
        lines.append(f"- **Last {k}**: {ds} ({ago}d ago)")

    lines.extend(["", "## 2. BIOMETRICS, NUTRITION & RECENT LIFE CONTEXT"])
    if d["body_metrics"]:
        bm = d["body_metrics"][-1]
        bm_days = (today - datetime.strptime(bm["date"], "%Y-%m-%d").date()).days
        recent7_w = [float(r["weight_kg"]) for r in d["body_metrics"][-7:] if r.get("weight_kg")]
        avg7_w = f"{sum(recent7_w)/len(recent7_w):.2f} kg" if recent7_w else "N/A"
        lines.append(f"- **Weight**: Latest {bm['weight_kg']} kg on {bm['date']} ({bm_days}d ago) | Recent 7-entry avg: {avg7_w}" + (" **[STALE >7d]**" if bm_days > 7 else ""))
    if d["nutrition"]:
        nu = d["nutrition"][-1]
        nu_days = (today - datetime.strptime(nu["date"], "%Y-%m-%d").date()).days
        recent7_n = d["nutrition"][-7:]
        avg_cal = sum(float(r["calories"]) for r in recent7_n if r.get("calories")) / max(1, len(recent7_n))
        avg_pro = sum(float(r["protein_g"]) for r in recent7_n if r.get("protein_g")) / max(1, len(recent7_n))
        lines.append(f"- **Nutrition**: Latest {nu['calories']} kcal / {nu['protein_g']}g P on {nu['date']} ({nu_days}d ago) | Recent 7-entry avg: {avg_cal:.0f} kcal, {avg_pro:.1f}g P" + (" **[STALE >7d]**" if nu_days > 7 else ""))
    for ck in d["checkins"][-5:]:
        lines.append(f"- **Check-In ({ck['date']})**: Sleep={ck['sleep_hours'] or '?'}h | Energy={ck['energy_1_10'] or '?'} | Stress={ck['stress_1_10'] or '?'} | {ck['soreness_notes']} | {ck['life_context']}")

    lines.extend(["", "## 3. 14-DAY MUSCLE VOLUME & FRESHNESS", "| Muscle | 14d Sets | Avg/Wk | Last Trained |", "| :--- | :---: | :---: | :--- |"])
    for m in sorted(set(list(d["muscle_last_date"].keys()) + list(d["muscle_sets_14d"].keys()))):
        ld = d["muscle_last_date"].get(m, "Never")
        ago = (today - datetime.strptime(ld, "%Y-%m-%d").date()).days if ld != "Never" else 999
        s14 = d["muscle_sets_14d"][m]
        lines.append(f"| {m} | {s14} | {s14/2:.1f} | {ld} ({ago}d ago) |")

    lines.extend(["", "## 4. RECENT 5 SESSIONS"])
    for w in reversed(d["workouts"][-5:]):
        lines.append(f"- `{w['date']}` **{w['session_type']}** ({w['session_name']}) — {w['duration_min'] or '?'}m (`{w['workout_id']}`)")

    lines.extend(["", "## 5. ACTIVE EXERCISE BASELINES & CLINICAL FLAGS", "| Exercise | Last Session | Best | Clinical Flags |", "| :--- | :--- | :---: | :--- |"])
    for r in d["ex_rows"]:
        # Keep brief focused: skip retired/unused lifts >60d unless needed
        if r["days_ago"] > 60:
            continue
        f_txt = "; ".join(r["flags"]) if r["flags"] else "OK"
        lines.append(f"| `{r['eid']}` | {r['last_date']} ({r['days_ago']}d): {r['last_str']} | {r['best']} | {f_txt} |")

    with open(BRIEF_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return d


def main():
    d = write_concise_brief()
    today = d["today"]
    print("==================================================")
    print("   REAL-TIME COACHING TELEMETRY & DIAGNOSTICS     ")
    print("==================================================")
    print(f"Reference Date: {today.isoformat()} | Sessions: {len(d['workouts'])} total ({d['sessions_7d']} in 7d, {d['sessions_14d']} in 14d, {d['sessions_30d']} in 30d)")
    print(f"Rule 9 Status: {d['consec_upper']} consecutive upper sessions since last Legs ({'HARD-LOCKED TO LEGS' if d['consec_upper'] >= 2 else 'UNLOCKED — Push/Pull/Legs eligible'})")
    for k in ["Push", "Pull", "Legs"]:
        d_str = d["last_by_type"].get(k, "Never")
        days_ago = (today - datetime.strptime(d_str, "%Y-%m-%d").date()).days if d_str != "Never" else 999
        print(f"  - Last {k:4s}: {d_str} ({days_ago} days ago)")

    print("\n--- BIOMETRICS, NUTRITION & LIFE CONTEXT ---")
    if d["body_metrics"]:
        last_bm = d["body_metrics"][-1]
        bm_days = (today - datetime.strptime(last_bm["date"], "%Y-%m-%d").date()).days
        flag = " [CRITICAL STALE DATA: LOG MORNING WEIGHT]" if bm_days > 7 else ""
        print(f"  - Latest Weigh-In : {last_bm['date']} ({bm_days}d ago) -> {last_bm['weight_kg']} kg{flag}")
    if d["nutrition"]:
        last_nu = d["nutrition"][-1]
        nu_days = (today - datetime.strptime(last_nu["date"], "%Y-%m-%d").date()).days
        flag = " [CRITICAL STALE DATA: LOG CALORIES/PROTEIN]" if nu_days > 7 else ""
        print(f"  - Latest Nutrition: {last_nu['date']} ({nu_days}d ago) -> {last_nu['calories']} kcal, {last_nu['protein_g']}g P{flag}")
    if d["checkins"]:
        last_ck = d["checkins"][-1]
        print(f"  - Latest Check-In : {last_ck['date']} | Sleep={last_ck['sleep_hours'] or '?'}h | Energy={last_ck['energy_1_10'] or '?'} | Stress={last_ck['stress_1_10'] or '?'} | Context: {last_ck['life_context']}")

    print("\n--- MUSCLE FRESHNESS & 14-DAY WORKING VOLUME ---")
    for m in sorted(set(list(d["muscle_last_date"].keys()) + list(d["muscle_sets_14d"].keys()))):
        ld = d["muscle_last_date"].get(m, "Never")
        days_ago = (today - datetime.strptime(ld, "%Y-%m-%d").date()).days if ld != "Never" else 999
        print(f"  - {m:16s}: {d['muscle_sets_14d'][m]:2d} sets/14d (~{d['muscle_sets_14d'][m]/2:.1f}/wk) | Last: {ld} ({days_ago}d ago)")

    print("\n--- EXERCISE BASELINES & CLINICAL FLAGS ---")
    for r in d["ex_rows"]:
        flag_str = f" | FLAGS: {'; '.join(r['flags'])}" if r["flags"] else ""
        print(f"  - {r['eid']:24s} | Last ({r['last_date']}, {r['days_ago']:2d}d): {r['last_str']} | Best: {r['best']}{flag_str}")
    print(f"\nConcise brief updated: {BRIEF_MD}")


if __name__ == "__main__":
    main()
