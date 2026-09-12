from datetime import timedelta
import uuid
from typing import List
import logging
from dotenv import load_dotenv
from worker.celery_app import process_image_batch, celery_app
from celery.result import AsyncResult
load_dotenv()
logger = logging.getLogger(__name__)

# Old face processing code was moved to Celery worker / face_processor microservice.

import os
async def get_signed_urls(filenames: List[str], space_id : str, s3_client):
     bucket_name = os.getenv("S3_BUCKET_NAME")
     response_data =[]
     for name in filenames:
        file_extension = name.split(".")[-1].lower()
        unique_name = f"{uuid.uuid4()}.{file_extension}"
        storage_path = f"spaces/{space_id}/uploads/{unique_name}"
        content_type_map = {
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "png": "image/png",
    "webp": "image/webp"
}
        content_type = content_type_map.get(file_extension, "application/octet-stream")
            # 2. Generate the Signed URL (Valid for 15 mins)
        signed_url = s3_client.generate_presigned_url(
            'put_object',
            Params={
                'Bucket': bucket_name,
                'Key': storage_path,
                'ContentType': content_type
            },
            ExpiresIn=900
        )
# Storarge path is client will send again through process.
        response_data.append({
                "original_name": name,
                "signed_url": signed_url,
                "storage_path": storage_path ,
                
                
            })
     return {"urls" : response_data}            
    


async def call_face_embedding_service(paths, space_id, user_id):
   # await httpx_client.post(os.getenv("MODEL_MICRO_SERVICE_URL_FACE"), json={"storage_paths": paths, "space_id": space_id},timeout=30)

    
    # job_id = await push_job(paths=paths, space_id=space_id, redis_conn=redis_client, email=email)




    job_ids = push_job(paths=paths, space_id=space_id, user_id=user_id)


    return {
         "status" : "Accepted",
         "message": f"{len(paths)} images split into {len(job_ids)} jobs and queued.",
         "space_id": space_id,
         "job_id": job_ids
    }

BATCH_SIZE= 20
BATCH_SIZE = 20

def push_job(paths: list[str], space_id: str, user_id: str):
    job_ids = []
    batches = [paths[i:i + BATCH_SIZE] for i in range(0, len(paths), BATCH_SIZE)]

    for batch in batches:
        result = process_image_batch.delay(batch, space_id, user_id)
        job_ids.append(result.id)   # Celery gives you the job id, you don't need uuid.uuid4() yourself

    return job_ids

    

    

    # async with rabbitmq_client.channel() as channel:
    #     queue = await channel.declare_queue(
    #         "image_queue",
    #         durable=True,
    #         arguments={"x-queue-type": "quorum",
    #                    'x-dead-letter-exchange': '',              # use default exchange
    #     'x-dead-letter-routing-key': 'image_queue_failed'}
    #     )
    #     image_queue = await channel.declare_queue(
    #         "image_queue_failed",
    #         durable=True
    #     )
    #     await channel.default_exchange.publish(
    #         aio_pika.Message(
    #             body=json.dumps(job_data).encode(),
    #             delivery_mode=aio_pika.DeliveryMode.PERSISTENT  
    #         ),
    #         routing_key="image_queue"
    #     )
    
    # return job_id
    # # await run_in_threadpool(rabbitmq_client.publish_work, job_data)

    # # await redis_conn.set(f"job_status:{job_data['job_id']}", "queued")
    # # await redis_conn.lpush(QUEUE, json.dumps(job_data))
    # # return job_id

async def get_job_status(job_id: str):
    res = AsyncResult(job_id, app=celery_app)
    state = res.state
    if state == "SUCCESS":
        return "completed"
    elif state == "FAILURE":
        return "failed"
    else:
        return "processing"