import redis
import json
import os
import time
import random
from concurrent.futures import ThreadPoolExecutor

REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))
MAX_WORKERS = int(os.getenv("MAX_WORKERS", 3))
MAX_RETRIES = int(os.getenv("MAX_RETRIES", 3))

redis_client = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)

def process_task(payload_str: str):
    payload = json.loads(payload_str)
    task_id = payload['task_id']
    retries = payload.get('retries', 0)
    
    print(f"[{task_id}] Started processing...")
    
    # Mark as PROCESSING
    redis_client.hset(f"task:{task_id}", "status", "PROCESSING")
    
    try:
        # Simulate a long-running operation
        time.sleep(5)
        
        # Simulate a random failure (20% chance) to test retry logic
        if random.random() < 0.2:
            raise ValueError("Simulated transient processing error")
            
        # Success!
        result_msg = f"Task completed successfully for user {payload['parameters'].get('user_id', 'unknown')}."
        redis_client.hset(f"task:{task_id}", mapping={
            "status": "COMPLETED",
            "result": result_msg
        })
        print(f"[{task_id}] Completed successfully.")

    except Exception as e:
        print(f"[{task_id}] Failed: {str(e)}")
        if retries < MAX_RETRIES:
            # Re-enqueue with incremented retry count
            payload['retries'] += 1
            print(f"[{task_id}] Retrying ({payload['retries']}/{MAX_RETRIES})...")
            # Push to the Right side so it goes to the back of the line
            redis_client.rpush("task_queue", json.dumps(payload))
            redis_client.hset(f"task:{task_id}", "status", "PENDING")
        else:
            # Mark as permanently failed
            redis_client.hset(f"task:{task_id}", mapping={
                "status": "FAILED",
                "error_message": str(e)
            })
            print(f"[{task_id}] Max retries reached. Marked as FAILED.")

def main():
    print(f"Worker started. Listening to 'task_queue' with {MAX_WORKERS} concurrent workers...")
    
    # Thread pool for handling tasks concurrently
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        while True:
            try:
                # BLPOP blocks until an item is available in 'task_queue'
                # It returns a tuple: (queue_name, item_data)
                result = redis_client.blpop("task_queue", timeout=0)
                if result:
                    _, payload_str = result
                    # Submit the task to the thread pool so the loop can immediately wait for the next task
                    executor.submit(process_task, payload_str)
            except Exception as e:
                print(f"Worker loop error: {e}")
                time.sleep(1) # Prevent tight loop on Redis connection failure

if __name__ == "__main__":
    main()