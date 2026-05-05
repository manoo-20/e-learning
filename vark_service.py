from typing import Dict, List, Tuple
from datetime import datetime, timedelta
from models import db, UserInteraction, LearningStyle, LearningStyleHistory, UserInterest
import numpy as np

class VARKService:
    """VARK Learning Style Inference Service"""
    
    # Weights for different interaction types
    INTERACTION_WEIGHTS = {
        'VIDEO_WATCH': {'visual': 3, 'auditory': 2, 'kinesthetic': 0, 'reading_writing': 0},
        'DOCUMENT_READ': {'visual': 1, 'auditory': 0, 'kinesthetic': 0, 'reading_writing': 3},
        'QUIZ_ATTEMPT': {'visual': 0, 'auditory': 0, 'kinesthetic': 3, 'reading_writing': 1},
        'CODING_EXERCISE': {'visual': 0, 'auditory': 0, 'kinesthetic': 3, 'reading_writing': 1},
        'AUDIO_LISTEN': {'visual': 0, 'auditory': 3, 'kinesthetic': 0, 'reading_writing': 0},
        'DISCUSSION_PARTICIPATE': {'visual': 0, 'auditory': 3, 'kinesthetic': 1, 'reading_writing': 1},
        'NOTE_TAKING': {'visual': 1, 'auditory': 0, 'kinesthetic': 0, 'reading_writing': 3},
        'DIAGRAM_VIEW': {'visual': 3, 'auditory': 0, 'kinesthetic': 0, 'reading_writing': 0},
        'LAB_EXERCISE': {'visual': 1, 'auditory': 0, 'kinesthetic': 3, 'reading_writing': 0},
    }
    
    # Resource type weights
    RESOURCE_WEIGHTS = {
        'VIDEO': {'visual': 3, 'auditory': 2, 'kinesthetic': 0, 'reading_writing': 0},
        'DOCUMENT': {'visual': 1, 'auditory': 0, 'kinesthetic': 0, 'reading_writing': 3},
        'QUIZ': {'visual': 0, 'auditory': 0, 'kinesthetic': 3, 'reading_writing': 1},
        'ASSIGNMENT': {'visual': 0, 'auditory': 0, 'kinesthetic': 3, 'reading_writing': 1},
        'AUDIO': {'visual': 0, 'auditory': 3, 'kinesthetic': 0, 'reading_writing': 0},
    }
    
    @staticmethod
    def infer_learning_style(user_id: int, min_data_points: int = 1) -> Dict:
        """Infer learning style from user interactions"""
        
        # Get user interactions
        interactions = UserInteraction.query.filter_by(user_id=user_id).all()
        
        if len(interactions) < min_data_points:
            # Fallback: Infer from interests (Onboarding Data)
            return VARKService.infer_from_interests(user_id, len(interactions))
        
        # Calculate scores
        scores = VARKService._calculate_vark_scores(interactions)
        
        # Determine dominant style
        dominant_style = VARKService._determine_dominant_style(scores)
        
        # Calculate confidence
        confidence = VARKService._calculate_confidence(len(interactions), scores)
        
        # Create or update learning style
        learning_style = LearningStyle.query.filter_by(user_id=user_id).first()
        
        if not learning_style:
            learning_style = LearningStyle(user_id=user_id)
            db.session.add(learning_style)
        
        learning_style.visual_score = scores['visual']
        learning_style.auditory_score = scores['auditory']
        learning_style.kinesthetic_score = scores['kinesthetic']
        learning_style.reading_writing_score = scores['reading_writing']
        learning_style.dominant_style = dominant_style
        learning_style.confidence = confidence
        learning_style.data_points = len(interactions)
        learning_style.last_inferred = datetime.utcnow()
        
        # Drift Detection: Save history if style changed significantly
        last_history = LearningStyleHistory.query.filter_by(user_id=user_id).order_by(LearningStyleHistory.timestamp.desc()).first()
        
        # Check if significant change (drift) occurred or if no history exists
        should_save_history = False
        if not last_history:
            should_save_history = True
        else:
            # Simple drift check: if dominant style changed or any score shifted by >15 points
            if last_history.dominant_style != dominant_style:
                should_save_history = True
            else:
                for style in ['visual', 'auditory', 'kinesthetic', 'reading_writing']:
                    old_score = getattr(last_history, f"{style}_score")
                    new_score = scores[style]
                    if abs(old_score - new_score) > 15:
                        should_save_history = True
                        break
        
        if should_save_history:
            history = LearningStyleHistory(
                user_id=user_id,
                visual_score=scores['visual'],
                auditory_score=scores['auditory'],
                kinesthetic_score=scores['kinesthetic'],
                reading_writing_score=scores['reading_writing'],
                dominant_style=dominant_style
            )
            db.session.add(history)

        db.session.commit()
        
        return {
            'visual_score': scores['visual'],
            'auditory_score': scores['auditory'],
            'kinesthetic_score': scores['kinesthetic'],
            'reading_writing_score': scores['reading_writing'],
            'dominant_style': dominant_style,
            'confidence': confidence,
            'data_points': len(interactions),
            'description': VARKService._get_style_description(dominant_style),
            'recommendations': VARKService._get_style_recommendations(dominant_style)
        }
    
    @staticmethod
    def infer_from_interests(user_id: int, interaction_count: int) -> Dict:
        """Estimate learning style based on onboarding interests"""
        interests = UserInterest.query.filter_by(user_id=user_id).all()
        
        if not interests:
             return VARKService._create_default_style(user_id, interaction_count)
             
        scores = {'visual': 20, 'auditory': 20, 'kinesthetic': 20, 'reading_writing': 20}
        
        # Map interests to likely styles
        for i in interests:
            topic = i.interest.lower()
            if topic in ['web', 'design', 'frontend', 'ui/ux', 'graphics', 'art']:
                scores['visual'] += 40
            elif topic in ['python', 'java', 'coding', 'dev', 'engineering', 'javascript', 'c++', 'react', 'machine learning', 'ml']:
                scores['kinesthetic'] += 40 # Coding is doing
            elif topic in ['data', 'science', 'math', 'sql', 'analysis', 'data-science']:
                scores['reading_writing'] += 30
                scores['visual'] += 10 # Charts
            elif topic in ['podcast', 'communication', 'language', 'history']:
                 scores['auditory'] += 40
        
        # Normalize
        max_s = max(scores.values())
        norm = {k: int(v/max_s*100) for k,v in scores.items()}
        dom = VARKService._determine_dominant_style(norm)
        
        return {
            'visual_score': norm['visual'],
            'auditory_score': norm['auditory'],
            'kinesthetic_score': norm['kinesthetic'],
            'reading_writing_score': norm['reading_writing'],
            'dominant_style': dom,
            'confidence': 15.0, # Low confidence projection
            'data_points': interaction_count,
            'description': f"Projected based on your interest in {[i.interest for i in interests][0]}...",
            'recommendations': VARKService._get_style_recommendations(dom)
        }
    
    @staticmethod
    def _calculate_vark_scores(interactions: List[UserInteraction]) -> Dict[str, int]:
        """Calculate VARK scores from interactions"""
        
        scores = {'visual': 0, 'auditory': 0, 'kinesthetic': 0, 'reading_writing': 0}
        
        for interaction in interactions:
            # TIME DECAY WEIGHTING (Dynamic Weighting)
            # Recent interactions matter more. 
            # 0-7 days: 1.0x, 7-30 days: 0.7x, >30 days: 0.4x
            days_ago = (datetime.utcnow() - interaction.timestamp).days
            time_weight = 1.0
            if days_ago > 30:
                time_weight = 0.4
            elif days_ago > 7:
                time_weight = 0.7
            
            # Get duration weight (longer interactions = more weight)
            duration_weight = (min(interaction.duration / 60, 10) if interaction.duration else 1) * time_weight
            
            # Add score based on interaction type
            if interaction.interaction_type in VARKService.INTERACTION_WEIGHTS:
                weights = VARKService.INTERACTION_WEIGHTS[interaction.interaction_type]
                for style, weight in weights.items():
                    scores[style] += weight * duration_weight
            
            # Add score based on resource type
            if interaction.resource_type in VARKService.RESOURCE_WEIGHTS:
                weights = VARKService.RESOURCE_WEIGHTS[interaction.resource_type]
                for style, weight in weights.items():
                    scores[style] += weight * duration_weight
        
        # Normalize scores to 0-100
        max_score = max(scores.values()) if max(scores.values()) > 0 else 1
        normalized_scores = {
            style: int((score / max_score) * 100)
            for style, score in scores.items()
        }
        
        return normalized_scores
    
    @staticmethod
    def _determine_dominant_style(scores: Dict[str, int]) -> str:
        """Determine dominant learning style"""
        
        max_score = max(scores.values())
        
        # Check if multiple styles have similar high scores (multimodal)
        high_score_count = sum(1 for score in scores.values() if score >= max_score - 10)
        
        if high_score_count >= 2:
            return 'MULTIMODAL'
        
        # Find the dominant style
        for style, score in scores.items():
            if score == max_score:
                return style.upper()
        
        return 'MULTIMODAL'
    
    @staticmethod
    def _calculate_confidence(data_points: int, scores: Dict[str, int]) -> float:
        """Calculate confidence based on data points and score distribution"""
        
        # Base confidence on data points
        if data_points < 20:
            base_confidence = 0.0
        elif data_points < 50:
            base_confidence = 50.0
        elif data_points < 100:
            base_confidence = 70.0
        elif data_points < 200:
            base_confidence = 85.0
        else:
            base_confidence = 95.0
        
        # Adjust based on score distribution
        # If scores are very similar, reduce confidence
        score_values = list(scores.values())
        score_std = np.std(score_values)
        
        if score_std < 10:  # Very similar scores
            base_confidence *= 0.8
        elif score_std > 30:  # Clear dominant style
            base_confidence = min(base_confidence * 1.1, 100.0)
        
        return round(base_confidence, 2)
    
    @staticmethod
    def _create_default_style(user_id: int, data_points: int) -> Dict:
        """Create default learning style for new users"""
        
        return {
            'visual_score': 50,
            'auditory_score': 50,
            'kinesthetic_score': 50,
            'reading_writing_score': 50,
            'dominant_style': 'MULTIMODAL',
            'confidence': 0.0,
            'data_points': data_points,
            'description': 'Not enough data yet. Keep using the platform to discover your learning style!',
            'recommendations': 'Try different types of content to help us understand your learning preferences.'
        }
    
    @staticmethod
    def _get_style_description(style: str) -> str:
        """Get description for learning style"""
        
        descriptions = {
            'VISUAL': 'You learn best through visual aids like diagrams, charts, videos, and images. You have strong spatial awareness and remember faces better than names.',
            'AUDITORY': 'You learn best through listening to lectures, discussions, and audio content. You enjoy verbal explanations and remember conversations well.',
            'KINESTHETIC': 'You learn best through hands-on practice, experiments, and interactive exercises. You prefer learning by doing and physical activities.',
            'READING_WRITING': 'You learn best through reading texts and writing notes. You enjoy detailed written explanations and express yourself well in writing.',
            'MULTIMODAL': 'You benefit from a variety of learning methods and adapt well to different formats. You can learn effectively through multiple modalities.'
        }
        
        return descriptions.get(style, 'Your learning style is being analyzed.')
    
    @staticmethod
    def _get_style_recommendations(style: str) -> str:
        """Get recommendations for learning style"""
        
        recommendations = {
            'VISUAL': 'Focus on video lectures, infographics, diagrams, and visual demonstrations. Use color coding and mind maps for note-taking.',
            'AUDITORY': 'Try podcasts, audio lectures, and participate in discussions. Read content aloud and explain concepts to others.',
            'KINESTHETIC': 'Engage with coding exercises, labs, and practical projects. Take breaks to move around and use hands-on learning tools.',
            'READING_WRITING': 'Take detailed notes, read documentation thoroughly, and write summaries. Create lists and organize information in written form.',
            'MULTIMODAL': 'Mix different learning methods for optimal results. Experiment with various content types to find what works best for each topic.'
        }
        
        return recommendations.get(style, 'Keep exploring different content types.')
    
    @staticmethod
    def get_content_recommendations_for_style(style: str) -> List[str]:
        """Get content type recommendations for a learning style"""
        
        content_map = {
            'VISUAL': ['VIDEO', 'DIAGRAM', 'INFOGRAPHIC', 'PRESENTATION'],
            'AUDITORY': ['AUDIO', 'PODCAST', 'DISCUSSION', 'LECTURE'],
            'KINESTHETIC': ['QUIZ', 'ASSIGNMENT', 'LAB', 'CODING_EXERCISE'],
            'READING_WRITING': ['DOCUMENT', 'ARTICLE', 'BOOK', 'NOTES'],
            'MULTIMODAL': ['VIDEO', 'DOCUMENT', 'QUIZ', 'DISCUSSION']
        }
        
        return content_map.get(style, content_map['MULTIMODAL'])
    
    @staticmethod
    def analyze_learning_pattern(user_id: int, days: int = 30) -> Dict:
        """Analyze learning patterns over time"""
        
        since = datetime.utcnow() - timedelta(days=days)
        interactions = UserInteraction.query.filter(
            UserInteraction.user_id == user_id,
            UserInteraction.timestamp >= since
        ).all()
        
        if not interactions:
            pass # Continue to generate empty structure
        
        # Analyze by day of week and hour
        day_distribution = {}
        hour_distribution = {}
        type_distribution = {}
        
        # Daily activity for chart (last N days)
        daily_activity = []
        for i in range(days):
            date = (datetime.utcnow() - timedelta(days=days-1-i)).date()
            daily_activity.append({
                'date': date.isoformat(),
                'day': date.strftime('%a'),
                'minutes': 0
            })
            
        activity_map = {d['date']: d for d in daily_activity}
        
        for interaction in interactions:
            # Day of week
            day = interaction.timestamp.strftime('%A')
            day_distribution[day] = day_distribution.get(day, 0) + 1
            
            # Hour of day
            hour = interaction.timestamp.hour
            hour_distribution[hour] = hour_distribution.get(hour, 0) + 1
            
            # Interaction type
            itype = interaction.interaction_type
            type_distribution[itype] = type_distribution.get(itype, 0) + 1
            
            # Daily activity
            date_str = interaction.timestamp.date().isoformat()
            if date_str in activity_map:
                # Add duration (default 5 mins if not set)
                duration = interaction.duration if interaction.duration else 300 
                activity_map[date_str]['minutes'] += int(duration / 60)
        
        # Find peak times
        peak_day = max(day_distribution, key=day_distribution.get) if day_distribution else None
        peak_hour = max(hour_distribution, key=hour_distribution.get) if hour_distribution else None
        
        return {
            'total_interactions': len(interactions),
            'day_distribution': day_distribution,
            'hour_distribution': hour_distribution,
            'type_distribution': type_distribution,
            'daily_activity': daily_activity,
            'peak_day': peak_day,
            'peak_hour': peak_hour,
            'insights': VARKService._generate_pattern_insights(day_distribution, hour_distribution, type_distribution)
        }
    
    @staticmethod
    def _generate_pattern_insights(day_dist: Dict, hour_dist: Dict, type_dist: Dict) -> List[str]:
        """Generate insights from learning patterns"""
        
        insights = []
        
        # Day insights
        if day_dist:
            peak_day = max(day_dist, key=day_dist.get)
            insights.append(f"You're most active on {peak_day}s")
        
        # Hour insights
        if hour_dist:
            peak_hour = max(hour_dist, key=hour_dist.get)
            if 6 <= peak_hour < 12:
                insights.append("You're a morning learner")
            elif 12 <= peak_hour < 18:
                insights.append("You prefer afternoon learning sessions")
            else:
                insights.append("You're a night owl learner")
        
        # Type insights
        if type_dist:
            top_type = max(type_dist, key=type_dist.get)
            if 'VIDEO' in top_type:
                insights.append("You engage heavily with video content")
            elif 'QUIZ' in top_type or 'ASSIGNMENT' in top_type:
                insights.append("You're practice-oriented")
            elif 'DOCUMENT' in top_type:
                insights.append("You prefer reading and text-based learning")
        
        return insights
