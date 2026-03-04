import json
import sys
import os
from unittest.mock import patch, MagicMock

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from worker import process_task

# We mock time.sleep so our tests run instantly instead of waiting 5 seconds
@patch("worker.redis_client")
@patch("worker.time.sleep") 
@patch("worker.random.random", return_value=0.5) # Force a number > 0.2 so it NEVER fails
def test_process_task_success(mock_random, mock_sleep, mock_redis):
    # Arrange
    payload = {
        "task_id": "test-success-id",
        "task_type": "report",
        "parameters": {"user_id": "123"},
        "retries": 0
    }
    
    # Act
    process_task(json.dumps(payload))
    
    # Assert
    # Should be called twice: once for PROCESSING, once for COMPLETED
    assert mock_redis.hset.call_count == 2
    
    # Verify the last call marked it as COMPLETED
    last_call_args = mock_redis.hset.call_args[1].get('mapping')
    assert last_call_args["status"] == "COMPLETED"

@patch("worker.redis_client")
@patch("worker.time.sleep")
@patch("worker.random.random", return_value=0.1) # Force a number < 0.2 so it ALWAYS fails
def test_process_task_retry(mock_random, mock_sleep, mock_redis):
    # Arrange
    payload = {
        "task_id": "test-fail-id",
        "task_type": "report",
        "parameters": {},
        "retries": 0
    }
    
    # Act
    process_task(json.dumps(payload))
    
    # Assert
    # It should push the task back to the right side of the queue for a retry
    assert mock_redis.rpush.called
    
    # Extract the payload pushed to Redis and verify retries incremented
    rpush_args = mock_redis.rpush.call_args[0]
    pushed_payload = json.loads(rpush_args[1])
    assert pushed_payload["retries"] == 1