import csv
f = r'd:\Workspace\fitness_coach\DATA\workout_sets.csv'
bodyweight = {'PULL_UP','BW_CALF_RAISE','FLOOR_CRUNCH','DEADBUG','LYING_LEG_RAISE','HANGING_KNEE_RAISE'}
bad = 0
with open(f, 'r') as fp:
    r = csv.DictReader(fp)
    for row in r:
        if row['exercise_id'] in bodyweight and row['units'] == 'kg':
            bad += 1
            print('Bad: ' + row['exercise_id'] + ' ' + row['set_id'] + ' units=' + row['units'] + ' load=' + row['load'])
print('Total bodyweight sets with units=kg: ' + str(bad))