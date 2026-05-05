from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class User(db.Model):
    """User model"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255))
    role = db.Column(db.String(20), default='STUDENT')  # STUDENT, INSTRUCTOR, ADMIN
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    interactions = db.relationship('UserInteraction', backref='user', lazy=True, cascade='all, delete-orphan')
    learning_behavior = db.relationship('LearningBehavior', backref='user', uselist=False, cascade='all, delete-orphan')
    learning_style = db.relationship('LearningStyle', backref='user', uselist=False, cascade='all, delete-orphan')
    consent = db.relationship('UserConsent', backref='user', uselist=False, cascade='all, delete-orphan')
    recommendations = db.relationship('CourseRecommendation', backref='user', lazy=True, cascade='all, delete-orphan')
    
    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'role': self.role,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'interests': [i.interest for i in self.interests]
        }

class UserInterest(db.Model):
    """User stated interests from onboarding"""
    __tablename__ = 'user_interests'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    interest = db.Column(db.String(50), nullable=False)  # e.g., "Web Development", "Data Science"
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationship
    user = db.relationship('User', backref=db.backref('interests', lazy=True, cascade='all, delete-orphan'))


class Course(db.Model):
    """Course model"""
    __tablename__ = 'courses'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    difficulty = db.Column(db.String(20))  # BEGINNER, INTERMEDIATE, ADVANCED
    duration_hours = db.Column(db.Integer)
    tags = db.Column(db.String(500))  # Comma-separated tags
    instructor_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'difficulty': self.difficulty,
            'duration_hours': self.duration_hours,
            'tags': self.tags.split(',') if self.tags else [],
            'instructor_id': self.instructor_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'modules': [m.to_dict() for m in self.modules]
        }

    def to_summary_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'difficulty': self.difficulty,
            'duration_hours': self.duration_hours,
            'tags': self.tags.split(',') if self.tags else [],
            'instructor_id': self.instructor_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'module_count': len(self.modules)
        }

class Module(db.Model):
    """Course module"""
    __tablename__ = 'modules'
    
    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    order = db.Column(db.Integer, default=0)
    
    # Relationships
    course = db.relationship('Course', backref=db.backref('modules', lazy=True, cascade='all, delete-orphan'))
    
    def to_dict(self):
        return {
            'id': self.id,
            'course_id': self.course_id,
            'title': self.title,
            'order': self.order,
            'lessons': [l.to_dict() for l in self.lessons]
        }

class Lesson(db.Model):
    """Course lesson"""
    __tablename__ = 'lessons'
    
    id = db.Column(db.Integer, primary_key=True)
    module_id = db.Column(db.Integer, db.ForeignKey('modules.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text)  # Markdown/HTML content
    video_url = db.Column(db.String(500))
    video_id = db.Column(db.String(50))  # YouTube ID
    duration_minutes = db.Column(db.Integer)
    order = db.Column(db.Integer, default=0)
    
    # Relationships
    module = db.relationship('Module', backref=db.backref('lessons', lazy=True, cascade='all, delete-orphan'))
    
    def to_dict(self):
        return {
            'id': self.id,
            'module_id': self.module_id,
            'title': self.title,
            'content': self.content,
            'video_url': self.video_url,
            'video_id': self.video_id,
            'duration_minutes': self.duration_minutes,
            'order': self.order
        }

class UserInteraction(db.Model):
    """User interaction tracking"""
    __tablename__ = 'user_interactions'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    session_id = db.Column(db.String(100))
    interaction_type = db.Column(db.String(50), nullable=False)  # CLICK, VIDEO_WATCH, QUIZ_ATTEMPT, etc.
    resource_type = db.Column(db.String(50))  # COURSE, LESSON, VIDEO, QUIZ, etc.
    resource_id = db.Column(db.Integer)
    duration = db.Column(db.Integer)  # in seconds
    interaction_metadata = db.Column(db.Text)  # JSON string (renamed from 'metadata' to avoid SQLAlchemy conflict)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'session_id': self.session_id,
            'interaction_type': self.interaction_type,
            'resource_type': self.resource_type,
            'resource_id': self.resource_id,
            'duration': self.duration,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None
        }

class LearningBehavior(db.Model):
    """Aggregated learning behavior"""
    __tablename__ = 'learning_behaviors'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), unique=True, nullable=False)
    total_time_spent = db.Column(db.BigInteger, default=0)  # in seconds
    avg_session_duration = db.Column(db.Integer, default=0)  # in seconds
    preferred_content_type = db.Column(db.String(50))  # VIDEO, TEXT, INTERACTIVE, etc.
    engagement_score = db.Column(db.Float, default=0.0)  # 0-100
    total_sessions = db.Column(db.Integer, default=0)
    courses_completed = db.Column(db.Integer, default=0)
    courses_in_progress = db.Column(db.Integer, default=0)
    average_quiz_score = db.Column(db.Float, default=0.0)
    last_updated = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'user_id': self.user_id,
            'total_time_spent': self.total_time_spent,
            'avg_session_duration': self.avg_session_duration,
            'preferred_content_type': self.preferred_content_type,
            'engagement_score': self.engagement_score,
            'total_sessions': self.total_sessions,
            'courses_completed': self.courses_completed,
            'courses_in_progress': self.courses_in_progress,
            'average_quiz_score': self.average_quiz_score,
            'last_updated': self.last_updated.isoformat() if self.last_updated else None
        }

class LearningStyle(db.Model):
    """VARK learning style"""
    __tablename__ = 'learning_styles'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), unique=True, nullable=False)
    visual_score = db.Column(db.Integer, default=50)  # 0-100
    auditory_score = db.Column(db.Integer, default=50)  # 0-100
    kinesthetic_score = db.Column(db.Integer, default=50)  # 0-100
    reading_writing_score = db.Column(db.Integer, default=50)  # 0-100
    dominant_style = db.Column(db.String(50))  # VISUAL, AUDITORY, KINESTHETIC, READING_WRITING, MULTIMODAL
    confidence = db.Column(db.Float, default=0.0)  # 0-100
    data_points = db.Column(db.Integer, default=0)
    last_inferred = db.Column(db.DateTime, default=datetime.utcnow)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'user_id': self.user_id,
            'visual_score': self.visual_score,
            'auditory_score': self.auditory_score,
            'kinesthetic_score': self.kinesthetic_score,
            'reading_writing_score': self.reading_writing_score,
            'dominant_style': self.dominant_style,
            'confidence': self.confidence,
            'data_points': self.data_points,
            'last_inferred': self.last_inferred.isoformat() if self.last_inferred else None
        }

class UserConsent(db.Model):
    """Privacy consent management"""
    __tablename__ = 'user_consents'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), unique=True, nullable=False)
    analytics_consent = db.Column(db.Boolean, default=False)
    personalization_consent = db.Column(db.Boolean, default=False)
    data_sharing_consent = db.Column(db.Boolean, default=False)
    marketing_consent = db.Column(db.Boolean, default=False)
    data_retention_days = db.Column(db.Integer, default=365)
    consent_version = db.Column(db.String(10), default='1.0')
    consent_date = db.Column(db.DateTime, default=datetime.utcnow)
    last_updated = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    ip_address = db.Column(db.String(45))
    user_agent = db.Column(db.String(500))
    
    def to_dict(self):
        return {
            'user_id': self.user_id,
            'analytics_consent': self.analytics_consent,
            'personalization_consent': self.personalization_consent,
            'data_sharing_consent': self.data_sharing_consent,
            'marketing_consent': self.marketing_consent,
            'data_retention_days': self.data_retention_days,
            'consent_version': self.consent_version,
            'consent_date': self.consent_date.isoformat() if self.consent_date else None,
            'last_updated': self.last_updated.isoformat() if self.last_updated else None
        }

class CourseRecommendation(db.Model):
    """Course recommendations"""
    __tablename__ = 'course_recommendations'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id'), nullable=False)
    recommendation_score = db.Column(db.Float)  # 0-100
    recommendation_type = db.Column(db.String(50))  # RULE_BASED, COLLABORATIVE, CONTENT_BASED, HYBRID, AI_GENERATED
    reasoning = db.Column(db.Text)
    learning_style_match = db.Column(db.Float)  # 0-100
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    clicked = db.Column(db.Boolean, default=False)
    clicked_at = db.Column(db.DateTime)
    enrolled = db.Column(db.Boolean, default=False)
    enrolled_at = db.Column(db.DateTime)
    dismissed = db.Column(db.Boolean, default=False)
    feedback_rating = db.Column(db.Integer)  # 1-5 stars
    
    # Relationship
    course = db.relationship('Course', backref='recommendations')
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'course_id': self.course_id,
            'course': self.course.to_dict() if self.course else None,
            'recommendation_score': self.recommendation_score,
            'recommendation_type': self.recommendation_type,
            'reasoning': self.reasoning,
            'learning_style_match': self.learning_style_match,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'clicked': self.clicked,
            'enrolled': self.enrolled
        }

class TestResult(db.Model):
    """Test result tracking"""
    __tablename__ = 'test_results'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    topic = db.Column(db.String(100))
    difficulty = db.Column(db.String(50))
    score = db.Column(db.Float, nullable=False)
    correct_answers = db.Column(db.Integer)
    total_questions = db.Column(db.Integer)
    passed = db.Column(db.Boolean)
    completed_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationship
    user = db.relationship('User', backref=db.backref('test_results', lazy=True, cascade='all, delete-orphan'))
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'title': self.title,
            'topic': self.topic,
            'difficulty': self.difficulty,
            'score': self.score,
            'correct_answers': self.correct_answers,
            'total_questions': self.total_questions,
            'passed': self.passed,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None
        }

class LearningStyleHistory(db.Model):
    """Historical tracking of learning style to detect drift"""
    __tablename__ = 'learning_style_history'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    visual_score = db.Column(db.Integer)
    auditory_score = db.Column(db.Integer)
    kinesthetic_score = db.Column(db.Integer)
    reading_writing_score = db.Column(db.Integer)
    dominant_style = db.Column(db.String(50))
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationship
    user = db.relationship('User', backref=db.backref('style_history', lazy=True, cascade='all, delete-orphan'))

class SessionSummary(db.Model):
    """AI-generated summary of a learning session"""
    __tablename__ = 'session_summaries'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    session_id = db.Column(db.String(100), nullable=False)
    summary_text = db.Column(db.Text)
    key_concepts_learned = db.Column(db.Text)  # JSON or comma-separated
    duration_minutes = db.Column(db.Integer)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationship
    user = db.relationship('User', backref=db.backref('session_summaries', lazy=True, cascade='all, delete-orphan'))

class ConceptMastery(db.Model):
    """Tracking user mastery of specific concepts"""
    __tablename__ = 'concept_mastery'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    concept = db.Column(db.String(100), nullable=False)  # e.g., "Python Loops", "React Hooks"
    mastery_score = db.Column(db.Float, default=0.0)  # 0-100
    confidence_level = db.Column(db.Float, default=0.0)  # 0-100 (System confidence in this score)
    last_assessed = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationship
    user = db.relationship('User', backref=db.backref('concept_mastery', lazy=True, cascade='all, delete-orphan'))
