import os

# This script writes exercise_classifier.py in multiple small appends
path = r'd:\Workspace\fitness_coach\scripts\exercise_classifier.py'

# Clear the file first
with open(path, 'w', encoding='utf-8') as f:
    f.write('')
print('Cleared file')

# Now append in small chunks
def append(text):
    with open(path, 'a', encoding='utf-8') as f:
        f.write(text)

# Part 1: Header and imports
append('"""')
append('exercise_classifier.py - Unified Canonical Exercise Classification Engine')
append('Single source of truth for exercise ID matching, muscle grouping, equipment validation,')
append('and load convention enforcement. Used by ingestion, audits, brief generator, and mobile export.')
append('"""')
append('')
append('import os')
append('import csv')
append('import re')
append('from typing import Optional, Dict, List, Tuple, Set')
append('from dataclasses import dataclass')
append('from difflib import get_close_matches')
append('')
append('')
append('@dataclass')
append('class ExerciseInfo:')
append('    """Canonical exercise metadata from exercise_catalog.csv"""')
append('    exercise_id: str')
append('    exercise_name: str')
append('    primary_muscle: str')
append('    secondary_muscles: str')
append('    equipment: str')
append('    default_rep_range: str')
append('    default_rest_sec: int')
append('    load_convention: str  # per_hand, combined, machine_pin, bw_plus')
append('    tier_priority: str    # Tier 1, Tier 2, Tier 3')
append('    deprecated: bool = False')
append('')

print('Part 1 done')