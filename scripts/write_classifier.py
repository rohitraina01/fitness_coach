# Write exercise_classifier.py in chunks
path = r'd:\Workspace\fitness_coach\scripts\exercise_classifier.py'

# Part 1: Imports and ExerciseInfo
part1 = '''"""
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
    load_convention: str  # 'per_hand', 'combined', 'machine_pin', 'bw_plus'
    tier_priority: str    # 'Tier 1', 'Tier 2', 'Tier 3'
    deprecated: bool = False


class ExerciseClassifier:
    """Unified classifier for all exercise-related logic."""
    
    MUSCLE_GROUP_MAP = {
        'chest': 'Chest',
        'upper chest': 'Upper Chest',
        'sternal chest': 'Chest',
        'mid chest': 'Chest',
        'anterior delts': 'Anterior Delts',
        'anterior deltoids': 'Anterior Delts',
        'front delts': 'Anterior Delts',
        'lateral delts': 'Lateral Delts',
        'side delts': 'Lateral Delts',
        'rear delts': 'Rear Delts',
        'rear deltoids': 'Rear Delts',
        'posterior delts': 'Rear Delts',
        'trapezius': 'Trapezius',
        'traps': 'Trapezius',
        'lats': 'Lats',
        'latissimus': 'Lats',
        'upper back': 'Upper Back',
        'rhomboids': 'Upper Back',
        'teres major': 'Lats',
        'biceps': 'Biceps',
        'brachialis': 'Biceps',
        'brachioradialis': 'Biceps',
        'triceps': 'Triceps',
        'anconeus': 'Triceps',
        'quads': 'Quads',
        'quadriceps': 'Quads',
        'vastus lateralis': 'Quads',
        'vastus medialis': 'Quads',
        'hamstrings': 'Hamstrings',
        'glutes': 'Glutes',
        'gluteus maximus': 'Glutes',
        'calves': 'Calves',
        'gastrocnemius': 'Calves',
        'abs': 'Abs',
        'obliques': 'Abs',
        'hip flexors': 'Hip Flexors',
        'psoas': 'Hip Flexors',
        'transverse abdominis': 'Abs',
        'core': 'Abs',
    }
'''

with open(path, 'w', encoding='utf-8') as f:
    f.write(part1)
print('Part 1 written')