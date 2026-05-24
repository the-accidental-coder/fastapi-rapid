import os
import sys

# Switch to demo_project root to read the database correctly
os.chdir("/home/somnath-chakraborty/Desktop/fastapi-test/fastapi-boilerplate/demo_project")

# Add the project directory and package directory to python path
sys.path.insert(0, "/home/somnath-chakraborty/Desktop/fastapi-test/fastapi-boilerplate/demo_project")
sys.path.insert(0, "/home/somnath-chakraborty/Desktop/fastapi-test/fastapi-boilerplate")

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_login_and_fetch_users():
    # 1. Attempt login with created admin
    print("Testing login endpoint...")
    login_data = {
        "username_or_email": "admin",
        "password": "adminpassword"
    }
    response = client.post("/auth/login", json=login_data)
    assert response.status_code == 200, f"Login failed: {response.text}"
    
    token_info = response.json()
    assert "access_token" in token_info
    assert token_info["token_type"] == "bearer"
    print("Login successful! Token acquired.")
    
    token = token_info["access_token"]
    
    # 2. Get list of users using token
    print("Testing auth protected user listing endpoint...")
    headers = {
        "Authorization": f"Bearer {token}"
    }
    response = client.get("/auth/users", headers=headers)
    assert response.status_code == 200, f"Fetch users failed: {response.text}"
    
    users = response.json()
    assert len(users) > 0
    admin_user = users[0]
    assert admin_user["username"] == "admin"
    assert admin_user["email"] == "admin@example.com"
    assert admin_user["is_admin"] is True
    print("Fetch users successful! Admin user verified in db.")
    print("ALL API INTEGRATION TESTS PASSED SUCCESSFULLY!")

if __name__ == "__main__":
    test_login_and_fetch_users()
