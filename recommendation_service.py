from typing import List, Dict, Tuple
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from collections import defaultdict
from models import db, User, Course, CourseRecommendation, UserInteraction, LearningStyle
from gemini_service import GeminiService
from vark_service import VARKService
import json

class RecommendationService:
    """Hybrid Recommendation Engine"""
    
    def __init__(self):
        self.gemini_service = GeminiService()
        self.cold_start_threshold = 5  # Minimum interactions before using ML
    
    def get_recommendations(
        self,
        user_id: int,
        count: int = 10,
        include_reasoning: bool = True,
        force_refresh: bool = False
    ) -> List[Dict]:
        """Get personalized course recommendations"""
        
        # Check if user has enough data for ML-based recommendations
        interaction_count = UserInteraction.query.filter_by(user_id=user_id).count()
        
        if interaction_count < self.cold_start_threshold:
            # Cold start: Use rule-based recommendations
            recommendations = self._rule_based_recommendations(user_id, count)
            rec_type = 'RULE_BASED'
        else:
            # Warm start: Use hybrid ML approach
            recommendations = self._hybrid_recommendations(user_id, count)
            rec_type = 'HYBRID'
        
        # Save recommendations to database
        self._save_recommendations(user_id, recommendations, rec_type)
        
        return recommendations[:count]
    
    def _rule_based_recommendations(self, user_id: int, count: int) -> List[Dict]:
        """Rule-based recommendations for new users (cold start)"""
        
        user = User.query.get(user_id)
        if not user:
            return []
            
        # Get user interests
        from models import UserInterest
        interests = [i.interest.lower() for i in UserInterest.query.filter_by(user_id=user_id).all()]
        
        recommendations = []
        
        # Get all courses
        all_courses = Course.query.all()
        
        for course in all_courses:
            score = 50.0  # Base score
            reasoning = []
            current_tags = [t.lower() for t in (course.tags.split(',') if course.tags else [])]
            
            # Rule 0: Match INTERESTS (Highest Priority)
            if interests:
                matches = [i for i in interests if any(i in t or i in course.title.lower() for t in current_tags)]
                if matches:
                    score += 40  # Massive boost
                    reasoning.append(f"Matches your interest in {matches[0].title()}")
            
            # Rule 1: Match difficulty with user experience
            # (In real app, get user experience from profile)
            if course.difficulty == 'BEGINNER':
                score += 20
                reasoning.append("Great for beginners")
            
            # Rule 2: Popular courses
            enrollment_count = self._get_enrollment_count(course.id)
            if enrollment_count > 100:
                score += 15
                reasoning.append("Popular course")
            
            # Rule 3: Trending courses (recent enrollments)
            if self._is_trending(course.id):
                score += 10
                reasoning.append("Trending now")
            
            recommendations.append({
                'course_id': course.id,
                'course': course.to_dict(),
                'score': score,
                'reasoning': ', '.join(reasoning),
                'type': 'RULE_BASED'
            })
        
        # Sort by score
        recommendations.sort(key=lambda x: x['score'], reverse=True)
        
        return recommendations
    
    def _hybrid_recommendations(self, user_id: int, count: int) -> List[Dict]:
        """Hybrid ML-based recommendations"""
        
        # Get recommendations from different methods
        collaborative_recs = self._collaborative_filtering(user_id, count)
        content_based_recs = self._content_based_filtering(user_id, count)
        learning_style_recs = self._learning_style_based(user_id, count)
        
        # Combine recommendations with weights
        combined = self._combine_recommendations(
            collaborative_recs,
            content_based_recs,
            learning_style_recs,
            weights={'collaborative': 0.4, 'content': 0.3, 'learning_style': 0.3}
        )
        
        # Enhance with Gemini AI
        enhanced = self._enhance_with_ai(user_id, combined)
        
        return enhanced
    
    def _collaborative_filtering(self, user_id: int, count: int) -> List[Dict]:
        """User-based collaborative filtering"""
        
        # Get all users and their course interactions
        user_course_matrix = self._build_user_course_matrix()
        
        if user_id not in user_course_matrix:
            return []
        
        # Find similar users
        similar_users = self._find_similar_users(user_id, user_course_matrix)
        
        # Get courses liked by similar users
        recommendations = []
        user_courses = set(user_course_matrix[user_id].keys())
        
        for similar_user_id, similarity in similar_users[:10]:
            for course_id, interaction_score in user_course_matrix[similar_user_id].items():
                if course_id not in user_courses:
                    course = Course.query.get(course_id)
                    if course:
                        score = similarity * interaction_score * 100
                        recommendations.append({
                            'course_id': course_id,
                            'course': course.to_dict(),
                            'score': score,
                            'reasoning': f'Users similar to you enjoyed this course',
                            'type': 'COLLABORATIVE'
                        })
        
        # Aggregate scores for same course
        course_scores = defaultdict(lambda: {'score': 0, 'count': 0, 'course': None, 'reasoning': ''})
        for rec in recommendations:
            course_scores[rec['course_id']]['score'] += rec['score']
            course_scores[rec['course_id']]['count'] += 1
            course_scores[rec['course_id']]['course'] = rec['course']
            course_scores[rec['course_id']]['reasoning'] = rec['reasoning']
        
        # Average scores
        final_recs = []
        for course_id, data in course_scores.items():
            final_recs.append({
                'course_id': course_id,
                'course': data['course'],
                'score': data['score'] / data['count'],
                'reasoning': data['reasoning'],
                'type': 'COLLABORATIVE'
            })
        
        final_recs.sort(key=lambda x: x['score'], reverse=True)
        return final_recs[:count]
    
    def _content_based_filtering(self, user_id: int, count: int) -> List[Dict]:
        """Content-based filtering using course similarity"""
        
        # Get courses user has interacted with
        user_interactions = UserInteraction.query.filter_by(
            user_id=user_id,
            resource_type='COURSE'
        ).all()
        
        if not user_interactions:
            return []
        
        user_course_ids = list(set([i.resource_id for i in user_interactions]))
        
        # Get all courses
        all_courses = Course.query.all()
        
        # Build course feature vectors
        course_vectors = {}
        for course in all_courses:
            course_vectors[course.id] = self._get_course_features(course)
        
        # Find similar courses
        recommendations = []
        for user_course_id in user_course_ids:
            if user_course_id not in course_vectors:
                continue
            
            user_course_vector = course_vectors[user_course_id]
            
            for course in all_courses:
                if course.id in user_course_ids:
                    continue  # Skip courses user already took
                
                similarity = self._calculate_course_similarity(
                    user_course_vector,
                    course_vectors[course.id]
                )
                
                if similarity > 0.3:  # Threshold
                    recommendations.append({
                        'course_id': course.id,
                        'course': course.to_dict(),
                        'score': similarity * 100,
                        'reasoning': f'Similar to courses you\'ve taken',
                        'type': 'CONTENT_BASED'
                    })
        
        recommendations.sort(key=lambda x: x['score'], reverse=True)
        return recommendations[:count]
    
    def _learning_style_based(self, user_id: int, count: int) -> List[Dict]:
        """Recommendations based on learning style"""
        
        # Get user's learning style
        learning_style = LearningStyle.query.filter_by(user_id=user_id).first()
        
        if not learning_style or learning_style.confidence < 50:
            return []
        
        # Get courses that match learning style
        all_courses = Course.query.all()
        recommendations = []
        
        for course in all_courses:
            # Calculate learning style match
            match_score = self._calculate_learning_style_match(course, learning_style)
            
            # CONFIDENCE-AWARE DIFFICULTY ADAPTATION
            # If system is confident in user's style, guide them to appropriate difficulty
            # High confidence users -> Can handle Advanced content in their style
            # Low confidence -> Stick to Beginner/Intermediate
            difficulty_penalty = 0
            if learning_style.confidence > 80:
                # High confidence: Boost Advanced, Penalize Beginner slightly (push for growth)
                if course.difficulty == 'ADVANCED': match_score += 10
                if course.difficulty == 'BEGINNER': difficulty_penalty = 5
            elif learning_style.confidence < 40:
                # Low confidence: Penalize Advanced heavily
                if course.difficulty == 'ADVANCED': difficulty_penalty = 20
            
            final_score = match_score - difficulty_penalty
            
            if final_score > 50:
                recommendations.append({
                    'course_id': course.id,
                    'course': course.to_dict(),
                    'score': final_score,
                    'reasoning': f'Matches your {learning_style.dominant_style} learning style',
                    'type': 'LEARNING_STYLE',
                    'learning_style_match': match_score
                })
        
        recommendations.sort(key=lambda x: x['score'], reverse=True)
        return recommendations[:count]
    
    def _combine_recommendations(
        self,
        collaborative: List[Dict],
        content_based: List[Dict],
        learning_style: List[Dict],
        weights: Dict[str, float]
    ) -> List[Dict]:
        """Combine recommendations from different methods"""
        
        combined_scores = defaultdict(lambda: {
            'score': 0,
            'course': None,
            'reasoning': [],
            'learning_style_match': 0
        })
        
        # Add collaborative filtering scores
        for rec in collaborative:
            course_id = rec['course_id']
            combined_scores[course_id]['score'] += rec['score'] * weights['collaborative']
            combined_scores[course_id]['course'] = rec['course']
            combined_scores[course_id]['reasoning'].append(rec['reasoning'])
        
        # Add content-based scores
        for rec in content_based:
            course_id = rec['course_id']
            combined_scores[course_id]['score'] += rec['score'] * weights['content']
            combined_scores[course_id]['course'] = rec['course']
            combined_scores[course_id]['reasoning'].append(rec['reasoning'])
        
        # Add learning style scores
        for rec in learning_style:
            course_id = rec['course_id']
            combined_scores[course_id]['score'] += rec['score'] * weights['learning_style']
            combined_scores[course_id]['course'] = rec['course']
            combined_scores[course_id]['reasoning'].append(rec['reasoning'])
            combined_scores[course_id]['learning_style_match'] = rec.get('learning_style_match', 0)
        
        # Convert to list
        final_recommendations = []
        for course_id, data in combined_scores.items():
            final_recommendations.append({
                'course_id': course_id,
                'course': data['course'],
                'score': data['score'],
                'reasoning': ' | '.join(set(data['reasoning'])),
                'learning_style_match': data['learning_style_match'],
                'type': 'HYBRID'
            })
        
        # BIAS-AWARE CONTENT SELECTION (Filter Bubble Breaker)
        # Ensure we don't just show one type of course.
        # If top 3 are same topic, boost others.
        final_recommendations.sort(key=lambda x: x['score'], reverse=True)
        
        if len(final_recommendations) > 3:
            top_tags = set()
            for rec in final_recommendations[:3]:
                if rec['course'] and rec['course']['tags']:
                    top_tags.update([t.lower() for t in rec['course']['tags']])
            
            # Boost diverse items lower in the list
            for rec in final_recommendations[3:]:
                is_diverse = True
                if rec['course'] and rec['course']['tags']:
                    course_tags = [t.lower() for t in rec['course']['tags']]
                    if any(t in top_tags for t in course_tags):
                        is_diverse = False
                
                if is_diverse:
                    rec['score'] *= 1.15  # 15% Diversity Boost
                    rec['reasoning'] += " (Broadens your horizon)"

        final_recommendations.sort(key=lambda x: x['score'], reverse=True)
        return final_recommendations
    
    def _enhance_with_ai(self, user_id: int, recommendations: List[Dict]) -> List[Dict]:
        """Enhance recommendations with Gemini AI insights"""
        
        # Get user's learning style and history
        learning_style = LearningStyle.query.filter_by(user_id=user_id).first()
        
        if not learning_style:
            return recommendations
        
        # Get completed courses
        completed_courses = self._get_completed_courses(user_id)
        
        # Use Gemini to enhance reasoning
        for rec in recommendations[:5]:  # Enhance top 5
            try:
                ai_response = self.gemini_service.generate_course_recommendations(
                    learning_style.dominant_style,
                    [c['title'] for c in completed_courses],
                    "Continue learning",
                    "Intermediate"
                )
                
                # Add AI-generated insights
                if isinstance(ai_response, dict) and 'recommendations' in ai_response:
                    for ai_rec in ai_response['recommendations']:
                        if ai_rec['title'].lower() in rec['course']['title'].lower():
                            rec['reasoning'] += f" | AI Insight: {ai_rec['reasoning']}"
                            break
            except:
                pass  # Continue without AI enhancement if it fails
        
        return recommendations
    
    def _build_user_course_matrix(self) -> Dict[int, Dict[int, float]]:
        """Build user-course interaction matrix"""
        
        matrix = defaultdict(dict)
        
        interactions = UserInteraction.query.filter_by(resource_type='COURSE').all()
        
        for interaction in interactions:
            user_id = interaction.user_id
            course_id = interaction.resource_id
            
            # Calculate interaction score (based on duration and type)
            score = 1.0
            if interaction.duration:
                score = min(interaction.duration / 3600, 5.0)  # Cap at 5
            
            if course_id in matrix[user_id]:
                matrix[user_id][course_id] += score
            else:
                matrix[user_id][course_id] = score
        
        return matrix
    
    def _find_similar_users(
        self,
        user_id: int,
        user_course_matrix: Dict[int, Dict[int, float]]
    ) -> List[Tuple[int, float]]:
        """Find users similar to the given user"""
        
        if user_id not in user_course_matrix:
            return []
        
        # Get all courses
        all_courses = set()
        for courses in user_course_matrix.values():
            all_courses.update(courses.keys())
        all_courses = sorted(all_courses)
        
        # Build vectors
        user_vector = np.array([
            user_course_matrix[user_id].get(course_id, 0)
            for course_id in all_courses
        ]).reshape(1, -1)
        
        similarities = []
        for other_user_id, courses in user_course_matrix.items():
            if other_user_id == user_id:
                continue
            
            other_vector = np.array([
                courses.get(course_id, 0)
                for course_id in all_courses
            ]).reshape(1, -1)
            
            similarity = cosine_similarity(user_vector, other_vector)[0][0]
            if similarity > 0:
                similarities.append((other_user_id, similarity))
        
        similarities.sort(key=lambda x: x[1], reverse=True)
        return similarities
    
    def _get_course_features(self, course: Course) -> np.ndarray:
        """Extract features from course for similarity calculation"""
        
        # Simple feature vector: [difficulty_encoded, duration_normalized, tag_features...]
        difficulty_map = {'BEGINNER': 1, 'INTERMEDIATE': 2, 'ADVANCED': 3}
        difficulty = difficulty_map.get(course.difficulty, 2)
        
        duration = course.duration_hours / 100 if course.duration_hours else 0.5
        
        # Tag features (simple bag of words)
        tags = course.tags.split(',') if course.tags else []
        tag_features = [1 if tag.strip() in tags else 0 for tag in ['python', 'java', 'web', 'ml', 'data']]
        
        return np.array([difficulty, duration] + tag_features)
    
    def _calculate_course_similarity(self, vec1: np.ndarray, vec2: np.ndarray) -> float:
        """Calculate similarity between two courses"""
        return cosine_similarity(vec1.reshape(1, -1), vec2.reshape(1, -1))[0][0]
    
    def _calculate_learning_style_match(self, course: Course, learning_style: LearningStyle) -> float:
        """Calculate how well a course matches user's learning style"""
        
        # This is simplified - in real app, courses would have metadata about content types
        # For now, use tags and description
        
        score = 50.0  # Base score
        
        tags = course.tags.lower() if course.tags else ''
        description = course.description.lower() if course.description else ''
        
        if learning_style.dominant_style == 'VISUAL':
            if 'video' in tags or 'visual' in tags or 'diagram' in description:
                score += 30
        elif learning_style.dominant_style == 'AUDITORY':
            if 'audio' in tags or 'lecture' in tags or 'discussion' in description:
                score += 30
        elif learning_style.dominant_style == 'KINESTHETIC':
            if 'hands-on' in tags or 'project' in tags or 'practice' in description:
                score += 30
        elif learning_style.dominant_style == 'READING_WRITING':
            if 'reading' in tags or 'documentation' in tags or 'text' in description:
                score += 30
        
        return min(score, 100)
    
    def _get_enrollment_count(self, course_id: int) -> int:
        """Get number of enrollments for a course"""
        return UserInteraction.query.filter_by(
            resource_type='COURSE',
            resource_id=course_id
        ).distinct(UserInteraction.user_id).count()
    
    def _is_trending(self, course_id: int, days: int = 7) -> bool:
        """Check if course is trending"""
        from datetime import datetime, timedelta
        since = datetime.utcnow() - timedelta(days=days)
        
        recent_count = UserInteraction.query.filter(
            UserInteraction.resource_type == 'COURSE',
            UserInteraction.resource_id == course_id,
            UserInteraction.timestamp >= since
        ).count()
        
        return recent_count > 10
    
    def _get_completed_courses(self, user_id: int) -> List[Dict]:
        """Get courses completed by user"""
        # Simplified - in real app, track completion status
        interactions = UserInteraction.query.filter_by(
            user_id=user_id,
            resource_type='COURSE'
        ).all()
        
        course_ids = list(set([i.resource_id for i in interactions]))
        courses = Course.query.filter(Course.id.in_(course_ids)).all()
        
        return [c.to_dict() for c in courses]
    
    def _save_recommendations(self, user_id: int, recommendations: List[Dict], rec_type: str):
        """Save recommendations to database"""
        
        for rec in recommendations:
            existing = CourseRecommendation.query.filter_by(
                user_id=user_id,
                course_id=rec['course_id']
            ).first()
            
            if not existing:
                recommendation = CourseRecommendation(
                    user_id=user_id,
                    course_id=rec['course_id'],
                    recommendation_score=rec['score'],
                    recommendation_type=rec_type,
                    reasoning=rec['reasoning'],
                    learning_style_match=rec.get('learning_style_match', 0)
                )
                db.session.add(recommendation)
        
        db.session.commit()
