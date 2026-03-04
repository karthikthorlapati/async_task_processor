from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import redis
import uuid
import json
import os

app = FastAPI()

# Connect to Redis
REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))
redis_client = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)

class TaskRequest(BaseModel):
    task_type: str
    parameters: dict

@app.post("/tasks", status_code=202)
async def submit_task(request: TaskRequest):
    task_id = str(uuid.uuid4())
    
    # 1. Initialize task state in a Redis Hash
    redis_client.hset(f"task:{task_id}", mapping={
        "status": "PENDING",
        "task_type": request.task_type
    })
    
    # 2. Prepare payload for the queue
    payload = {
        "task_id": task_id,
        "task_type": request.task_type,
        "parameters": request.parameters,
        "retries": 0
    }
    
    # 3. Push to the Redis List (Queue)
    redis_client.lpush("task_queue", json.dumps(payload))
    
    return {"task_id": task_id, "status": "PENDING"}

@app.get("/tasks/{task_id}")
async def get_task_status(task_id: str):
    # Retrieve all fields for this task from the Redis Hash
    task_data = redis_client.hgetall(f"task:{task_id}")
    
    if not task_data:
        raise HTTPException(status_code=404, detail="Task not found")
        
    response = {
        "task_id": task_id,
        "status": task_data.get("status")
    }
    
    # Include result or error if they exist
    if "result" in task_data:
        response["result"] = task_data["result"]
    if "error_message" in task_data:
        response["error_message"] = task_data["error_message"]
        
    return response