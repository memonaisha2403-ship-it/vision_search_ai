try:
    from celery import Celery
except ImportError:
    Celery = None

from backend.services.generation_service import GenerationService

celery_app = Celery('visuforge', broker='redis://redis:6379/0', backend='redis://redis:6379/0') if Celery else None

if celery_app:
    @celery_app.task
    def generate_phase04_job(job_id):
        return GenerationService().run_job(job_id)
