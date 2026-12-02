import os

path = r'd:\Workspace\fitness_coach\scripts\exercise_classifier.py'

# Write the file in parts
parts = []

# Part 1: Header and imports
parts.append('"""')
parts.append('exercise_classifier.py - Unified Canonical Exercise Classification Engine')
parts.append('Single source of truth for exercise ID matching, muscle grouping, equipment validation,')
parts.append('and load convention enforcement. Used by ingestion, audits, brief generator, and mobile export.')
parts.append('"""')
parts.append('')
parts.append('import os')
parts.append('import csv')
parts.append('import re')
parts.append('from typing import Optional, Dict, List, Tuple, Set')
parts.append('from dataclasses import dataclass')
parts.append('from difflib import get_close_matches')
parts.append('')
parts.append('')
parts.append('@dataclass')
parts.append('class ExerciseInfo:')
parts.append('    """Canonical exercise metadata from exercise_catalog.csv"""')
parts.append('    exercise_id: str')
parts.append('    exercise_name: str')
parts.append('    primary_muscle: str')
parts.append('    secondary_muscles: str')
parts.append('    equipment: str')
parts.append('    default_rep_range: str')
parts.append('    default_rest_sec: int')
parts.append('    load_convention: str  # per_hand, combined, machine_pin, bw_plus')
parts.append('    tier_priority: str    # Tier 1, Tier 2, Tier 3')
parts.append('    deprecated: bool = False')
parts.append('')

with open(path, 'w', encoding='utf-8') as f:
    f.write('\n'.join(parts))
print('Part 1 written')