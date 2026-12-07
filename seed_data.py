from app import create_app
from app.models import db
from app.utils.seed import seed_database

app = create_app()

def run_seed(reset=False):
    with app.app_context():
        if reset:
            print("Dropping all existing tables...")
            db.drop_all()
            print("Recreating database schema...")
            db.create_all()
        print("Seeding database with Milestone 1 initial data...")
        seed_database()
        print("Database successfully seeded!")

if __name__ == "__main__":
    import sys
    should_reset = "--reset" in sys.argv
    run_seed(reset=should_reset)
