from datetime import timedelta
import uuid
from typing import List
import logging
import aio_pika
from dotenv import load_dotenv
import json
load_dotenv()
logger = logging.getLogger(__name__)

            

async def get_signed_urls(filenames: List[str], space_id : str, bucket):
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
        blob = bucket.blob(storage_path)
        signed_url = blob.generate_signed_url(
                version="v4",
                expiration=timedelta(minutes=15),
                method="PUT",
                
              
            )
# Storarge path is client will send again through process.
        response_data.append({
                "original_name": name,
                "signed_url": signed_url,
                "storage_path": storage_path ,
                
                
            })
     return {"urls" : response_data}            
    


async def call_face_embedding_service(paths, space_id, email,rabbitmq_client):
   # await httpx_client.post(os.getenv("MODEL_MICRO_SERVICE_URL_FACE"), json={"storage_paths": paths, "space_id": space_id},timeout=30)

    
    # job_id = await push_job(paths=paths, space_id=space_id, redis_conn=redis_client, email=email)




    job_ids = await push_job(paths=paths, space_id=space_id, rabbitmq_connection=rabbitmq_client, email=email)


    return {
         "status" : "Accepted",
         "message": f"{len(paths)} images split into {len(job_ids)} jobs and queued.",
         "space_id": space_id,
         "job_id": job_ids
    }

BATCH_SIZE= 20
async def push_job(paths : list[str], space_id : str,rabbitmq_connection, email: str):
    job_ids= []

    
    channel = await rabbitmq_connection.channel(
        publisher_confirms = True
    )

    try:
        for i in range(0,len(paths), BATCH_SIZE):
            batch = paths[i : i + BATCH_SIZE]
           
            job_id = str(uuid.uuid4())
            job_data = {
        "job_id": job_id,
        "payload": {
            "storage_paths": batch,
            "space_id": space_id,
            "notification_email" : email
            }
            }
            await channel.default_exchange.publish(
                aio_pika.Message(
                body=json.dumps(job_data).encode(),
                delivery_mode=aio_pika.DeliveryMode.PERSISTENT  
            ),
            routing_key="image_queue"
        )
            job_ids.append(job_id)
        
    except Exception as e:
        logger.error(f"Failed pushing jobs: {str(e)}")
        raise
    finally:
        await channel.close()
    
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

    # # Pushing the job to the Redis queue
    # # await redis_conn.set(f"job_status:{job_data['job_id']}", "queued")
    # # await redis_conn.lpush(QUEUE, json.dumps(job_data))
    # # return job_id