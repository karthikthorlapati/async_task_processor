from fastapi.testclient import TestClient
from unittest.mock import patch
import sys
import os

# Add the parent directory to the path so we can import main
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from main import app

client = TestClient(app)

@patch("main.redis_client")
def test_submit_task_success(mock_redis):
    # Act
    response = client.post(
        "/tasks",
        json={"task_type": "report_generation", "parameters": {"user_id": "123"}}
    )
    
    # Assert
    assert response.status_code == 202
    data = response.json()
    assert "task_id" in data
    assert data["status"] == "PENDING"
    
    # Verify Redis was called to save state and push to queue
    assert mock_redis.hset.called
    assert mock_redis.lpush.called

@patch("main.redis_client")
def test_get_task_status_found(mock_redis):
    # Arrange: Mock Redis to return a fake task
    mock_redis.hgetall.return_value = {
        "status": "COMPLETED", 
        "result": "Report generated."
    }
    
    # Act
    response = client.get("/tasks/fake-uuid-123")
    
    # Assert
    assert response.status_code == 200
    assert response.json()["status"] == "COMPLETED"
    assert response.json()["result"] == "Report generated."

@patch("main.redis_client")
def test_get_task_status_not_found(mock_redis):
    # Arrange: Mock Redis to return empty (task doesn't exist)
    mock_redis.hgetall.return_value = {}
    
    # Act
    response = client.get("/tasks/non-existent-uuid")
    
    # Assert
    assert response.status_code == 404