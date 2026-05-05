from app import app
from models import Course, User, UserInterest

with app.app_context():
    course_count = Course.query.count()
    user_count = User.query.count()
    print(f"Courses: {course_count}")
    print(f"Users: {user_count}")
    
    # Check current user (alice)
    alice = User.query.filter_by(username='alice').first()
    if alice:
        print(f"Alice ID: {alice.id}, Created: {alice.created_at}")
        interests = UserInterest.query.filter_by(user_id=alice.id).count()
        print(f"Alice Interests: {interests}")
