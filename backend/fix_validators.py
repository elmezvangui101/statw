import re

with open('app/models/data_pipeline.py', 'r') as f:
    content = f.read()

# Pattern to find @field_validator lines and add @classmethod after them
pattern = r'(    @field_validator\([^)]+\)\n    )(def )'
replacement = r'\1@classmethod\n    \2'

content = re.sub(pattern, replacement, content)

with open('app/models/data_pipeline.py', 'w') as f:
    f.write(content)

print("Added @classmethod to all field_validator methods")
