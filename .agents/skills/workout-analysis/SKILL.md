---
name: workout-analysis
description: Analyzes an ingested workout against historical baselines, evaluates progressive overload, flags plateaus/form spikes/fatigue crashes, and provides strict coaching feedback.
---

# SKILL: WORKOUT ANALYSIS

## 1. PURPOSE & INVOCATION TRIGGER
Triggered immediately following workout ingestion or when evaluating training progression over recent sessions.

## 2. INPUTS & PREREQUISITES
- Live diagnostic brief from `python scripts/coach_brief_context.py`.
- Historical records from `DATA/workout_sets.csv`, `DATA/workouts.csv`, `DATA/daily_checkin.csv`, `DATA/body_metrics.csv`, and `DATA/nutrition.csv`.
- Current programming rules in `COACHING_RULES.md`, `MASTER_COACH_PROMPT.md`, and `GOALS.md`.

## 3. STEP-BY-STEP PROCEDURE
1. **Run Clinical Diagnostics (`python scripts/coach_brief_context.py`)**:
   - Inspect every automated flag before writing feedback:
     - **STAGNANT / BELOW PEAK**: Identify lifts that stalled or regressed across ≥2 sessions and diagnose root cause (frequency gap, protein deficit, sleep, or exercise order).
     - **FORM AUDIT (> +25% sudden rep/load jump)**: Never blindly praise sudden leaps—explicitly instruct trainee to verify full ROM, tempo, and zero bounce.
     - **FATIGUE CRASH (≥ 40% Set 1 → Set 2 drop)**: Diagnose 0-RIR burnout, inadequate rest, or glycogen depletion.
     - **STALE NUTRITION / WEIGH-IN DATA (> 7 days)**: Explicitly call out missing weight, calories, protein, or sleep logs as a limiting coaching blind spot.
2. **Double Progression Evaluation**:
   - Compare load, reps, and RIR against the most recent session of the exact same `exercise_id`.
   - Classify each movement: **Progression**, **Maintained**, or **Regression**.
3. **Volume, Cadence & Fatigue Audit**:
   - Audit session duration against the 50–55 min cap and detect unprescribed junk sets/dropsets.
   - Audit 14-day training frequency and muscle volume against `GOALS.md`.
4. **Formulate Strict Coaching Evaluation (Coach Backbone)**:
   - Follow the 7-stage protocol in `MASTER_COACH_PROMPT.md`.
   - Zero unearned praise; never flip scientifically sound programming merely to appease a remark.

## 4. OUTPUTS
- Coaching analysis section appended to the workout markdown log.
- Updated `COACH_MEMORY.md` and `CURRENT_STATUS.md`.
- Strict, actionable feedback presented to trainee.
