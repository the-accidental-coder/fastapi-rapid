import os
import sys
from unittest.mock import patch

# Switch directory to demo_project
os.chdir("/home/somnath-chakraborty/Desktop/fastapi-test/fastapi-boilerplate/demo_project")

# Add the parent package directory and the current directory to path
sys.path.insert(0, "/home/somnath-chakraborty/Desktop/fastapi-test/fastapi-boilerplate")

from fastapi_rapid.commands.createadmin import run_createadmin

@patch("questionary.text")
@patch("questionary.password")
def test_admin_creation(mock_password, mock_text):
    # Mocking inputs for createadmin
    # Username: admin
    # Email: admin@example.com
    # Password: adminpassword
    # Confirm: adminpassword
    mock_text.side_effect = [
        type('MockPrompt', (), {'ask': lambda: "admin"}),
        type('MockPrompt', (), {'ask': lambda: "admin@example.com"})
    ]
    mock_password.side_effect = [
        type('MockPrompt', (), {'ask': lambda: "adminpassword"}),
        type('MockPrompt', (), {'ask': lambda: "adminpassword"})
    ]

    print("Running createadmin command...")
    run_createadmin()
    print("createadmin test run finished.")

if __name__ == "__main__":
    test_admin_creation()
