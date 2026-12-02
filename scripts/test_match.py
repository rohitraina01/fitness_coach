import sys
sys.path.insert(0, r'd:\Workspace\fitness_coach\scripts')
from ingest_workout import load_catalog, match_exercise

catalog = load_catalog()

test_lines = [
    "Lat Pulldown 50kg x 10, 10, 8 (1 RIR)",
    "Seated Cable Row 65kg x 12, 12, 10 (2 RIR)",
    "Pull Up x 5, 4, 3 (0 RIR)",
    "Rear Delt Fly 17.5kg x 12, 12, 11",
    "EZ Bar Curl 20kg x 12, 10, 8",
    "Floor Crunch x 15, 12, 10",
    "Deadbug x 12, 10, 8",
]

for line in test_lines:
    eid, name = match_exercise(line, catalog)
    print(line + ' -> ' + str(eid) + ' (' + str(name) + ')')