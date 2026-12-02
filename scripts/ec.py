# Simple script to create exercise_classifier.py
import os

# Read the template from a separate file
with open(r'd:\Workspace\fitness_coach\scripts\exercise_classifier_template.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Write to destination
with open(r'd:\Workspace\fitness_coach\scripts\exercise_classifier.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("Done")