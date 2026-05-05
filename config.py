import os
from datetime import timedelta

class Config:
    """Base configuration"""
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///adaptive_learning.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Gemini AI Configuration
    GEMINI_API_KEY = 'AIzaSyCl1zPkJHkPT8MIZAuUafCn-30Gt-fISaE'
    GEMINI_PROJECT_ID = 'projects/83810955718'
    GEMINI_PROJECT_NUMBER = '83810955718'
    GEMINI_MODEL = 'gemini-2.0-flash'  # Stable 2.0 model
    
    # Analytics Configuration
    MIN_DATA_POINTS_FOR_INFERENCE = 20
    CONFIDENCE_THRESHOLD = 50.0
    ENGAGEMENT_WINDOW_DAYS = 30
    
    # Privacy Configuration
    DEFAULT_DATA_RETENTION_DAYS = 365
    CONSENT_VERSION = '1.0'
    ENABLE_DIFFERENTIAL_PRIVACY = True
    PRIVACY_EPSILON = 0.1  # Differential privacy parameter
    
    # Recommendation Configuration
    COLD_START_THRESHOLD = 5  # Number of interactions before ML kicks in
    RECOMMENDATION_COUNT = 10
    SIMILARITY_THRESHOLD = 0.3
    
    # Session Configuration
    PERMANENT_SESSION_LIFETIME = timedelta(days=7)
    SESSION_COOKIE_SECURE = False  # Set to True in production with HTTPS
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    
    # Celery Configuration
    CELERY_BROKER_URL = os.environ.get('REDIS_URL') or 'redis://localhost:6379/0'
    CELERY_RESULT_BACKEND = os.environ.get('REDIS_URL') or 'redis://localhost:6379/0'
    
    # CORS Configuration
    CORS_ORIGINS = ['http://localhost:3000', 'http://localhost:5000']
    
    # Pagination
    ITEMS_PER_PAGE = 20
    
    # File Upload
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file size
    UPLOAD_FOLDER = 'uploads'
    ALLOWED_EXTENSIONS = {'pdf', 'doc', 'docx', 'txt', 'mp4', 'mp3'}

class DevelopmentConfig(Config):
    """Development configuration"""
    DEBUG = True
    TESTING = False

class ProductionConfig(Config):
    """Production configuration"""
    DEBUG = False
    TESTING = False
    SESSION_COOKIE_SECURE = True
    
    # Override with production database
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'postgresql://user:password@localhost/adaptive_learning'

class TestingConfig(Config):
    """Testing configuration"""
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    WTF_CSRF_ENABLED = False

# Configuration dictionary
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}
