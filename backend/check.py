import sys
sys.path.insert(0, '.')
from sqlalchemy import create_engine, text

engine = create_engine('postgresql://postgres:root@localhost:5432/syscora')
with engine.connect() as conn:
    print("Users:", conn.execute(text('SELECT * FROM users')).fetchall())
    print("Enum:", conn.execute(text('SELECT enum_range(NULL::roleenum)')).fetchall())
