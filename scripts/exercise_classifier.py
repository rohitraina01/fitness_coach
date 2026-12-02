"""
exercise_classifier.py - Unified Canonical Exercise Classification Engine
Single source of truth for exercise ID matching, muscle grouping, equipment validation,
and load convention enforcement. Used by ingestion, audits, brief generator, and mobile export.
"""

import os
import csv
import re
from typing import Optional, Dict, List, Tuple, Set
from dataclasses import dataclass
from difflib import get_close_matches


@dataclass
class ExerciseInfo:
    """Canonical exercise metadata from exercise_catalog.csv"""
    exercise_id: str
    exercise_name: str
    primary_muscle: str
    secondary_muscles: str
    equipment: str
    default_rep_range: str
    default_rest_sec: int
    load_convention: str  # per_hand, combined, machine_pin, bw_plus
    tier_priority: str    # Tier 1, Tier 2, Tier 3
    deprecated: bool = False
    EQUIPMENT_INCREMENTS = {
        "Dumbbell": [1,2,3,4,5,7,8,10,12.5,15,17.5,20,22.5,25,27.5,30,32.5,35,37.5,40],
        "Cable": [2.5,5,7.5,10,15,20,25,30,35,40,45,50,55,60,65,70,75,80,85,90,95,100],
        "Machine": [5,10,15,20,25,30,35,40,45,50,55,60,65,70,75,80,85,90,95,100,110,120,130,140,150],
        "Barbell": [20,30,40,50,60,70,80,90,100,110,120,130,140,150,160,170,180,190,200],
        "Bodyweight": [0],
    }
    BANNED_EXERCISES = {"BARBELL_SQUAT","BACK_SQUAT","FRONT_SQUAT","HIP_THRUST","WALKING_LUNGE","ROMANIAN_DEADLIFT","DEADLIFT","BULGARIAN_SPLIT_SQUAT","STANDING_CALF_RAISE"}
    STRAP_MANDATORY = {"PULL_UP","LAT_PULLDOWN","SINGLE_ARM_LAT_PULLDOWN","SEATED_CABLE_ROW","CHEST_SUPPORTED_ROW","DB_SINGLE_ARM_ROW","STRAIGHT_ARM_PULLDOWN","BARBELL_ROW"}

    COMMON_ABBREVIATIONS = {
        "smith bench": "SMITH_BENCH", "smith press": "SMITH_BENCH",
        "pec deck": "PEC_DECK_FLY", "pec fly": "PEC_DECK_FLY", "cable fly": "PEC_DECK_FLY", "cable crossover": "PEC_DECK_FLY",
        "incline db": "INCLINE_DB_PRESS", "incline dumbbell": "INCLINE_DB_PRESS",
        "flat bench": "FLAT_BB_BENCH", "barbell bench": "FLAT_BB_BENCH", "db press": "FLAT_BB_BENCH", "dumbbell press": "FLAT_BB_BENCH",
        "lat pulldown": "LAT_PULLDOWN", "lat pull": "LAT_PULLDOWN",
        "cable row": "SEATED_CABLE_ROW", "seated row": "SEATED_CABLE_ROW",
        "rear delt": "REAR_DELT_FLY", "reverse pec deck": "REAR_DELT_FLY", "face pull": "FACE_PULL",
        "cable lateral": "CABLE_LATERAL_RAISE", "db lateral": "DB_LATERAL_RAISE", "dumbbell lateral": "DB_LATERAL_RAISE", "side lateral": "DB_LATERAL_RAISE",
        "overhead tricep": "OVERHEAD_TRICEPS_EXT", "overhead extension": "OVERHEAD_TRICEPS_EXT",
        "tricep pushdown": "TRICEPS_PUSHDOWN", "pushdown": "TRICEPS_PUSHDOWN", "rope pushdown": "ROPE_PUSHDOWN",
        "ez curl": "EZ_BAR_CURL", "ez bar curl": "EZ_BAR_CURL", "hammer curl": "HAMMER_CURL", "db curl": "HAMMER_CURL",
        "leg press": "LEG_PRESS", "leg ext": "LEG_EXTENSION", "leg extension": "LEG_EXTENSION", "leg curl": "LEG_CURL",
        "calf raise": "BW_CALF_RAISE", "bw calf": "BW_CALF_RAISE",
        "floor crunch": "FLOOR_CRUNCH", "crunch": "FLOOR_CRUNCH", "deadbug": "DEADBUG",
        "pull up": "PULL_UP", "chin up": "PULL_UP",
        "straight arm pulldown": "STRAIGHT_ARM_PULLDOWN", "straight arm": "STRAIGHT_ARM_PULLDOWN",
        "single arm pulldown": "SINGLE_ARM_LAT_PULLDOWN", "single arm lat": "SINGLE_ARM_LAT_PULLDOWN",
        "db row": "DB_SINGLE_ARM_ROW", "one arm row": "DB_SINGLE_ARM_ROW", "chest supported row": "CHEST_SUPPORTED_ROW",
        "t-bar row": "BARBELL_ROW", "barbell row": "BARBELL_ROW",
        "cable curl": "CABLE_CURL", "incline curl": "INCLINE_DB_CURL",
    }
    def __init__(self, catalog_path: Optional[str] = None):
        self.catalog_path = catalog_path or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "DATA", "exercise_catalog.csv")
        self.exercises: Dict[str, ExerciseInfo] = {}
        self._name_to_id: Dict[str, str] = {}
        self._token_index: Dict[str, Set[str]] = {}
        self._load_catalog()
        self._build_token_index()

    def _load_catalog(self):
        if not os.path.exists(self.catalog_path):
            raise FileNotFoundError(f"Exercise catalog not found: {self.catalog_path}")
        with open(self.catalog_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                eid = row["exercise_id"].strip()
                deprecated = row.get("deprecated", "").lower() in ("true", "1", "yes")
                info = ExerciseInfo(eid, row["exercise_name"].strip(), row["primary_muscle"].strip(), row.get("secondary_muscles", "").strip(), row["equipment"].strip(), row["default_rep_range"].strip(), int(row["default_rest_sec"] or 90), row["load_convention"].strip(), row["tier_priority"].strip(), deprecated)
                self.exercises[eid] = info
                nk = self._normalize_name(info.exercise_name); self._name_to_id[nk] = eid; self._name_to_id[eid.lower()] = eid

    def _normalize_name(self, name): return re.sub(r"[^a-z0-9]+", " ", name.lower()).strip()

    def _build_token_index(self):
        for eid, info in self.exercises.items():
            if info.deprecated: continue
            tokens = set(re.findall(r"\b[a-z]{3,}\b", self._normalize_name(info.exercise_name)))
            tokens.update(re.findall(r"\b[a-z]{3,}\b", eid.lower().replace("_", " ")))
            for t in tokens:
                if t not in self._token_index: self._token_index[t] = set()
                self._token_index[t].add(eid)    def match_exercise(self, raw_text: str, threshold: float = 0.6):
        if not raw_text or not raw_text.strip(): return None, None
        clean = self._normalize_name(raw_text)
        if any(w in clean for w in ["stretch", "mobility", "hip flexor", "hipflexor", "foam roll", "warmup", "warm up"]): return None, None
        if clean in self._name_to_id: eid = self._name_to_id[clean]; return eid, self.exercises[eid].exercise_name
        for name_key, eid in self._name_to_id.items():
            if name_key in clean or clean in name_key: return eid, self.exercises[eid].exercise_name
        for abbr, eid in self.COMMON_ABBREVIATIONS.items():
            if abbr in clean: return eid, self.exercises[eid].exercise_name
        text_tokens = set(re.findall(r"\b[a-z]{3,}\b", clean))
        text_tokens -= {"sets", "reps", "rir", "rpe", "dummy", "test", "per", "hand", "min", "drop", "set", "kg", "lbs", "weight", "load"}
        best_eid = None; best_score = 0.0
        for eid, info in self.exercises.items():
            if info.deprecated: continue
            name_tokens = set(re.findall(r"\b[a-z]{3,}\b", self._normalize_name(info.exercise_name)))
            name_tokens.update(re.findall(r"\b[a-z]{3,}\b", eid.lower().replace("_", " ")))
            if not name_tokens: continue
            overlap = len(text_tokens & name_tokens); union = len(text_tokens | name_tokens)
            score = overlap / union if union > 0 else 0.0
            primary_tokens = set(re.findall(r"\b[a-z]{3,}\b", info.primary_muscle.lower()))
            if text_tokens & primary_tokens: score += 0.15
            if score > best_score and score >= threshold: best_score = score; best_eid = eid
        if best_eid: return best_eid, self.exercises[best_eid].exercise_name
        matches = get_close_matches(clean, list(self._name_to_id.keys()), n=1, cutoff=0.7)
        if matches: eid = self._name_to_id[matches[0]]; return eid, self.exercises[eid].exercise_name
        return None, None
    def classify_muscle_group(self, exercise_id: str):
        info = self.exercises.get(exercise_id)
        if not info: return "OTHER"
        return self.MUSCLE_GROUP_MAP.get(info.primary_muscle.lower(), info.primary_muscle)
    def get_equipment_increments(self, exercise_id: str):
        info = self.exercises.get(exercise_id)
        if not info: return [2.5, 5.0]
        return self.EQUIPMENT_INCREMENTS.get(info.equipment, [2.5, 5.0])
    def validate_load_increment(self, exercise_id: str, current_load: float, proposed_load: float):
        increments = self.get_equipment_increments(exercise_id)
        if current_load <= 0:
            valid_starts = [w for w in increments if w <= proposed_load + 1e-9]
            if valid_starts: return True, f"Valid starting load (nearest increment: {max(valid_starts)} kg)"
            return False, f"Load {proposed_load} kg not aligned with equipment increments {increments[:5]}..."
        valid_next = [w for w in increments if w > current_load + 1e-9]
        if not valid_next: return False, f"No higher increments available beyond {current_load} kg"
        next_valid = min(valid_next)
        if abs(proposed_load - next_valid) < 1e-9: return True, f"Valid progression to next increment ({next_valid} kg)"
        if proposed_load == current_load: return True, "Same load (rep progression)"
        if proposed_load < current_load: return True, "Load reduction (back-off/drop set)"
        if proposed_load <= current_load * 1.10: return True, f"Micro-jump within 10% ({proposed_load:.1f} vs {current_load:.1f} kg)"
        return False, f"Jump from {current_load} to {proposed_load} kg exceeds next valid increment ({next_valid} kg)"
    def is_banned(self, exercise_id: str): return exercise_id in self.BANNED_EXERCISES
    def requires_straps(self, exercise_id: str): return exercise_id in self.STRAP_MANDATORY
    def get_load_convention(self, exercise_id: str):
        info = self.exercises.get(exercise_id); return info.load_convention if info else "unknown"
    def get_tier_priority(self, exercise_id: str):
        info = self.exercises.get(exercise_id); return info.tier_priority if info else "Tier 3"
    def get_default_rest(self, exercise_id: str):
        info = self.exercises.get(exercise_id); return info.default_rest_sec if info else 90
    def get_all_exercise_ids(self): return [eid for eid, info in self.exercises.items() if not info.deprecated]
    def get_tier1_exercises(self): return [eid for eid, info in self.exercises.items() if not info.deprecated and info.tier_priority == "Tier 1"]
_classifier_instance: Optional[ExerciseClassifier] = None

def get_classifier() -> ExerciseClassifier:
    global _classifier_instance
    if _classifier_instance is None: _classifier_instance = ExerciseClassifier()
    return _classifier_instance

def match_exercise(raw_text: str, catalog: Optional[Dict] = None) -> Tuple[Optional[str], Optional[str]]:
    clf = get_classifier(); return clf.match_exercise(raw_text)

def classify_exercise(name: str) -> Tuple[Optional[str], str]:
    clf = get_classifier(); eid, _ = clf.match_exercise(name)
    if eid: grp = clf.classify_muscle_group(eid); return eid, grp
    return None, "OTHER"

if __name__ == "__main__":
    clf = ExerciseClassifier()
    test_inputs = [
        "Lat Pulldown", "lat pulldown 50kg x 10", "Cable Lateral Raise",
        "DB Lateral Raise", "Incline DB Press", "Smith Bench",
        "Overhead Tricep Extension", "Seated Cable Row", "Rear Delt Fly",
        "EZ Bar Curl", "Hammer Curl", "Leg Press", "Leg Extension",
        "Leg Curl", "Bodyweight Calf Raise", "Floor Crunch", "Deadbug",
        "Pull Up", "Straight Arm Pulldown", "Single Arm Lat Pulldown",
        "Pec Deck", "Cable Tricep Pushdown",
    ]
    print("Exercise Matching Tests:"); print("-" * 60)
    for inp in test_inputs:
        eid, name = clf.match_exercise(inp)
        if eid:
            muscle = clf.classify_muscle_group(eid)
            tier = clf.get_tier_priority(eid)
            convention = clf.get_load_convention(eid)
            print(f"  OK '{inp}' -> {eid} ({name}) | Muscle: {muscle} | Tier: {tier} | Convention: {convention}")
        else:
            print(f"  FAIL '{inp}' -> NO MATCH")
    print("\nIncrement Validation Tests:"); print("-" * 60)
    test_loads = [
        ("DB_LATERAL_RAISE", 5.0, 7.0), ("DB_LATERAL_RAISE", 5.0, 5.0),
        ("CABLE_LATERAL_RAISE", 2.5, 5.0), ("CABLE_LATERAL_RAISE", 2.5, 7.5),
        ("INCLINE_DB_PRESS", 20.0, 22.5), ("INCLINE_DB_PRESS", 20.0, 25.0),
        ("SEATED_CABLE_ROW", 60.0, 65.0), ("SEATED_CABLE_ROW", 60.0, 70.0),
    ]
    for eid, curr, prop in test_loads:
        valid, msg = clf.validate_load_increment(eid, curr, prop)
        status = "OK" if valid else "FAIL"
        print(f"  {status} {eid}: {curr} -> {prop} kg: {msg}")