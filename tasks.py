from make_celery import celery
from gemini_service import GeminiService
from app import db # If you need DB access

gemini_service = GeminiService()

@celery.task(name='tasks.generate_course_async')
def generate_course_async(topic, difficulty, weeks, goal):
    """Background task to generate course content"""
    # This runs in a separate worker process
    course_data = gemini_service.generate_course_content(
        topic=topic,
        difficulty=difficulty,
        weeks=weeks,
        goal=goal
    )
    # You would typically save to DB here or cache the result
    return course_data
