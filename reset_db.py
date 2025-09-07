# reset_db.py
from app.db import SessionLocal, Workflow

def clear_workflows():
    db = SessionLocal()
    db.query(Workflow).delete()  # delete all rows
    db.commit()
    db.close()
    print("All workflow data cleared ✅")

if __name__ == "__main__":
    clear_workflows()
