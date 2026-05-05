import sys
import os
import unittest
from collections import defaultdict

# Add project root to path
sys.path.insert(0, os.path.dirname(__file__))

from app import app
from models import db, User, Course, UserInteraction
from recommendation_service import RecommendationService

class TestBiasMitigation(unittest.TestCase):
    def setUp(self):
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        self.ctx = app.app_context()
        self.ctx.push()
        db.create_all()
        
        # Create test user
        self.user = User(username='biasuser', email='bias@example.com')
        db.session.add(self.user)
        
        # Create 10 Python Beginner Courses (Redundancy set)
        for i in range(10):
            c = Course(title=f'Python Beg {i}', tags='python', difficulty='BEGINNER')
            db.session.add(c)
        
        # Create 1 niche Data Science Advanced Course
        self.niche_course = Course(title='Niche Data Sci', tags='data-science', difficulty='ADVANCED')
        db.session.add(self.niche_course)
        
        # Create 1 extremely popular Python course
        self.pop_course = Course(title='Super Popular Python', tags='python', difficulty='BEGINNER')
        db.session.add(self.pop_course)
        
        db.session.commit()
        
        # Simulate 1000 enrollments for the popular course (distinct users)
        for i in range(1000):
            u = User(username=f'user{i}', email=f'user{i}@example.com')
            db.session.add(u)
            db.session.flush() # Get user ID
            db.session.add(UserInteraction(
                user_id=u.id,
                resource_type='COURSE',
                resource_id=self.pop_course.id,
                interaction_type='COURSE_OPEN'
            ))
        db.session.commit()
        
        self.rec_service = RecommendationService()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.ctx.pop()

    def test_bias_mitigation_impact(self):
        """Verify that mitigation reduces redundancy and popularity bias"""
        print("\n--- Testing Bias-Aware Mitigation ---")
        
        # Get recommendations
        recs = self.rec_service.get_recommendations(self.user.id, count=5)
        
        # Results analysis
        titles = [r['course']['title'] for r in recs]
        print(f"Top 5 Recommendations: {titles}")
        
        # Count beginners
        beginners = [r for r in recs if r['course']['difficulty'] == 'BEGINNER']
        print(f"Num Beginners in top 5: {len(beginners)}")
        
        # The Niche course (Advanced) should be surfaced despite being different from the redundant set
        niche_present = any(r['course_id'] == self.niche_course.id for r in recs)
        print(f"Niche course present in top 5: {niche_present}")
        
        # Popular course should NOT be the only thing we see
        pop_pos = next((i for i, r in enumerate(recs) if r['course_id'] == self.pop_course.id), -1)
        print(f"Popular course rank (0-indexed): {pop_pos}")
        
        # Check reasons for 'Diversity balanced' or 'Popularity normalized'
        reasons = [r['reasoning'] for r in recs]
        mitigated = any("Diversity balanced" in res or "Popularity normalized" in res for res in reasons)
        print(f"Mitigation logic triggered in reasons: {mitigated}")
        
        self.assertTrue(mitigated, "Mitigation logic should be visible in reasoning")
        self.assertLessEqual(len(beginners), 4, "Should not only recommend beginners due to diversity penalty")

if __name__ == '__main__':
    unittest.main()
