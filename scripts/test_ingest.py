import sys
sys.path.insert(0, r'd:\Workspace\fitness_coach\scripts')
from ingest_workout import parse_notes_to_sets, load_catalog

catalog = load_catalog()

notes = """Lat Pulldown 50kg x 10, 10, 8 (1 RIR)
Seated Cable Row 65kg x 12, 12, 10 (2 RIR)
Pull Up x 5, 4, 3 (0 RIR)
Rear Delt Fly 17.5kg x 12, 12, 11
EZ Bar Curl 20kg x 12, 10, 8
Floor Crunch x 15, 12, 10
Deadbug x 12, 10, 8"""

sets = parse_notes_to_sets(notes, catalog)
for s in sets:
    print(s['exercise'] + ': load=' + str(s['load']) + ' ' + s['units'] + ' x' + str(s['reps']) + ' rir=' + str(s['rir']) + ' type=' + s['set_type'])