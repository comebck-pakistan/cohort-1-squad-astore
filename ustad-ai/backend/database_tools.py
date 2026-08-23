#deleting all rows from a table
# from app.database import SessionLocal
# from app.models import TestAttempt

# db = SessionLocal()

# db.query(TestAttempt).delete()

# db.commit()
# db.close()

# print("All records deleted.")

#deleting a table
from sqlalchemy import text
from app.database import engine

with engine.connect() as conn:
    conn.execute(text("DROP TABLE attempts;"))
    conn.commit()

print("Table deleted.")