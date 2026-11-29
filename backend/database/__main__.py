from pathlib import Path
from .core import db
sql=(Path(__file__).resolve().parents[1]/'migrations/001_initial.sql').read_text(encoding='utf-8')
db().batch([(s,()) for s in sql.split(';') if s.strip()])
print('Schema initialized.')
