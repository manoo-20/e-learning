import sys
import os
import unittest
from flask import session
sys.path.insert(0, os.path.dirname(__file__))

from app import app
from models import db, User, Course, LearningBehavior, LearningStyle
from recommendation_service import RecommendationService

class TestOnboarding(unittest.TestCase):
    def setUp(self):
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        self.app = app.test_client()
        self.rec_service = RecommendationService()
        
        with app.app_context():
            db.create_all()
            
            # Create test user
            self.user = User(username='newuser', email='new@example.com')
            db.session.add(self.user)
            
            # Create relevant courses
            self.course_python = Course(title='Python Start', tags='python,beginner', difficulty='BEGINNER')
            self.course_web = Course(title='Web Dev', tags='web,html', difficulty='BEGINNER')
            self.course_ml = Course(title='ML Pro', tags='ml,ai', difficulty='ADVANCED')
            
            db.session.add_all([self.course_python, self.course_web, self.course_ml])
            db.session.commit()

    def tearDown(self):
        with app.app_context():
            db.session.remove()
            db.drop_all()

    def test_onboarding_flow(self):
        """Test complete onboarding flow"""
        with app.app_context():
            # Login
            # Re-query user to avoid DetachedInstanceError
            user = User.query.filter_by(username='newuser').first()
            
            with self.app.session_transaction() as sess:
                sess['user_id'] = user.id
            
            # 1. Verify initial recommendations (Generic/Rule based)
            # Before onboarding, should get generic recommendations
            # (Assuming < 5 interactions)
            recs_before = self.rec_service.get_recommendations(user.id)
            # Both python and web are beginner, ml is advanced.
            # Scores should include 'BEGINNER' rule boost.
            
            # 2. Call Onboarding API (Select 'ml' and 'VISUAL')
            resp = self.app.post('/api/user/onboarding', json={
                'interests': ['ml'],
                'style': 'VISUAL'
            })
            self.assertEqual(resp.status_code, 200)
            
            # 3. Verify DB updates
            behavior = LearningBehavior.query.filter_by(user_id=user.id).first()
            self.assertEqual(behavior.interests, 'ml')
            self.assertEqual(behavior.preferred_content_type, 'VIDEO')
            
            style = LearningStyle.query.filter_by(user_id=user.id).first()
            self.assertEqual(style.dominant_style, 'VISUAL')
            self.assertEqual(style.visual_score, 70)
            
            # 4. Verify New Recommendations (Should prioritize ML despite it being advanced)
            recs_after = self.rec_service.get_recommendations(user.id)
            
            # Re-query course to ensure we have the ID safely (though usually ID is fine)
            # or just use the one we know exists based on logic
            course_ml = Course.query.filter_by(title='ML Pro').first()
            
            # Check if ML course is recommended with high score
            ml_rec = next((r for r in recs_after if r['course']['id'] == course_ml.id), None)
            self.assertIsNotNone(ml_rec)
            self.assertIn("Matches your interest in Ml", ml_rec['reasoning'])
            print("✅ Onboarding Logic Verified: Cold Start fixed by User Interests")

if __name__ == '__main__':
    unittest.main()
