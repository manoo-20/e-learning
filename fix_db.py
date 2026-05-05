from app import app, db
import os

with app.app_context():
    # Remove existing db file to force clean slate
    if os.path.exists('adaptive_learning.db'):
        os.remove('adaptive_learning.db')
        print("Removed existing database file.")
        
    print("Creating new database schema...")
    db.create_all()
    print("Database recreated successfully.")
