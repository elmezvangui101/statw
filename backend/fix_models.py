#!/usr/bin/env python3
import re

with open('app/models/data_pipeline.py', 'r') as f:
    content = f.read()

# Fix all field_validator methods to have @classmethod
content = re.sub(
    r'(    @field_validator\([^)]+\)\n    )(def )',
    r'\1@classmethod\n    \2',
    content
)

# Fix double backslashes in regex patterns  
content = re.sub(r"\\d", r"\\d", content)

with open('app/models/data_pipeline.py', 'w') as f:
    f.write(content)

print("Fixed validators")
