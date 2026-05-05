import sys
import os
import unittest
from flask import session
sys.path.insert(0, os.path.dirname(__file__))

from app import app
from models import db, User, Course, Module, Lesson, UserInteraction

class TestIntegrationFixes(unittest.TestCase):
    def setUp(self):
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        self.app = app.test_client()
        
        with app.app_context():
            db.create_all()
            
            # Create test user
            self.user = User(username='testuser', email='test@example.com')
            db.session.add(self.user)
            
            # Create test course
            self.course = Course(title='Test Course', difficulty='BEGINNER')
            db.session.add(self.course)
            db.session.commit()
            
            # Create module and lesson
            self.module = Module(course_id=self.course.id, title='Module 1')
            db.session.add(self.module)
            db.session.commit()
            
            self.lesson = Lesson(module_id=self.module.id, title='Lesson 1')
            db.session.add(self.lesson)
            db.session.commit()

    def tearDown(self):
        with app.app_context():
            db.session.remove()
            db.drop_all()

    def test_course_progress_calculation(self):
        """Test that course progress is calculated correctly"""
        with app.app_context():
            # Re-query objects to avoid DetachedInstanceError
            user = User.query.filter_by(username='testuser').first()
            course = Course.query.filter_by(title='Test Course').first()
            lesson = Lesson.query.filter_by(title='Lesson 1').first()

            # Login (simulate session)
            with self.app.session_transaction() as sess:
                sess['user_id'] = user.id
            
            # 1. Check initial progress (should be 0)
            resp = self.app.get(f'/course/{course.id}')
            self.assertIn(b'0% Complete', resp.data)
            
            # 2. Add interaction
            interaction = UserInteraction(
                user_id=user.id,
                interaction_type='LESSON_COMPLETE',
                resource_type='LESSON',
                resource_id=lesson.id,
                duration=60
            )
            db.session.add(interaction)
            db.session.commit()
            
            # 3. Check progress again (should be 100% since 1/1 lesson)
            resp = self.app.get(f'/course/{course.id}')
            # We expect logic roughly 100%
            self.assertIn(b'100% Complete', resp.data)
            print("✅ Course Progress Logic Verified: 0% -> 100%")

    def test_activity_pattern_api(self):
        """Test API for activity chart"""
        with app.app_context():
            user = User.query.filter_by(username='testuser').first()

            # Login
            with self.app.session_transaction() as sess:
                sess['user_id'] = user.id
                
            resp = self.app.get(f'/api/analytics/pattern/{user.id}')
            self.assertEqual(resp.status_code, 200)
            data = resp.get_json()
            
            self.assertIn('day_distribution', data)
            self.assertIn('type_distribution', data)
            print("✅ Activity Pattern API Verified: Structure correct")

if __name__ == '__main__':
    unittest.main()
