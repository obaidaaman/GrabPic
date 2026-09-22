from celery import Celery
import os, httpx
from dotenv import load_dotenv
load_dotenv()
redis_url = os.getenv('REDIS_URL', 'redis://localhost:6379/0')


if redis_url.startswith('rediss://') and 'ssl_cert_reqs' not in redis_url:
    joiner = '&' if '?' in redis_url else '?'
    redis_url += f"{joiner}ssl_cert_reqs=CERT_NONE"

celery_app = Celery(
    'grabpic',
    broker=redis_url,
    backend=redis_url,   
)

celery_app.conf.update(
    task_acks_late=True,         
    worker_prefetch_multiplier=1, 
    task_time_limit=300,          
)


@celery_app.task(
    bind=True,
    autoretry_for=(Exception,),   # if it fails, retry automatically
    retry_backoff=True,           # wait a bit longer each retry (10s, 20s, 40s...) instead of hammering immediately
    max_retries=3,
)
def process_image_batch(self, storage_paths, space_id, user_id):
    face_processor_url = os.getenv("MODEL_MICRO_SERVICE_URL", "http://127.0.0.1:8001/face/embedding").replace("/embedding", "/upload")
    response = httpx.post(
        face_processor_url,
        json={"storage_paths": storage_paths, "space_id": space_id, "user_id": user_id},
        timeout=httpx.Timeout(120.0, connect=10.0),
    )
    response.raise_for_status()  # if it's not a 200, this throws — and autoretry catches it and retries
    return {"status": "done", "space_id": space_id}