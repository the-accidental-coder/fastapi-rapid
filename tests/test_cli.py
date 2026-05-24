import os
import shutil
import pytest
from unittest.mock import patch
from fastapi_rapid.commands.startproject import run_startproject
from fastapi_rapid.commands.startapp import run_startapp

@pytest.fixture
def temp_project_dir(tmp_path):
    """Fixture that switches to a temp directory and cleans up after."""
    old_cwd = os.getcwd()
    os.chdir(tmp_path)
    yield tmp_path
    os.chdir(old_cwd)

@patch("questionary.select")
@patch("questionary.confirm")
def test_startproject_generation(mock_confirm, mock_select, temp_project_dir):
    """Test startproject scaffolds the expected files with auth and sqlite."""
    # Set up mocks for interactive prompts
    # 1. Virtual environment choice: None (to avoid running pip install in tests)
    # 2. Database choice: sqlite
    # 3. Auth choice: True
    mock_select.return_value.ask.side_effect = ["None", "sqlite"]
    mock_confirm.return_value.ask.return_value = True

    project_name = "test_project"
    run_startproject(project_name)

    # Check directories and files
    assert os.path.exists(project_name)
    assert os.path.exists(os.path.join(project_name, "app", "main.py"))
    assert os.path.exists(os.path.join(project_name, "app", "core", "config.py"))
    assert os.path.exists(os.path.join(project_name, "app", "db", "session.py"))
    assert os.path.exists(os.path.join(project_name, "app", "auth", "endpoints.py"))
    assert os.path.exists(os.path.join(project_name, "app", "auth", "models.py"))
    assert os.path.exists(os.path.join(project_name, "app", "auth", "service.py"))
    assert os.path.exists(os.path.join(project_name, "app", "auth", "schemas.py"))
    assert os.path.exists(os.path.join(project_name, "tests", "test_main.py"))
    assert os.path.exists(os.path.join(project_name, ".env"))
    assert os.path.exists(os.path.join(project_name, "requirements.txt"))
    assert os.path.exists(os.path.join(project_name, "pyproject.toml"))

    # Verify content of main.py has auth endpoints
    with open(os.path.join(project_name, "app", "main.py"), "r") as f:
        main_content = f.read()
    assert "auth_router" in main_content
    assert "/auth" in main_content

@patch("questionary.select")
@patch("questionary.confirm")
def test_startapp_generation(mock_confirm, mock_select, temp_project_dir):
    """Test startapp creates the app folder and registers router in main.py."""
    mock_select.return_value.ask.side_effect = ["None", "sqlite"]
    mock_confirm.return_value.ask.return_value = True

    project_name = "test_project"
    run_startproject(project_name)

    # Move inside the project directory as startapp requires running in root
    os.chdir(project_name)

    app_name = "items"
    run_startapp(app_name)

    # Check files
    assert os.path.exists(os.path.join("app", "items"))
    assert os.path.exists(os.path.join("app", "items", "__init__.py"))
    assert os.path.exists(os.path.join("app", "items", "endpoints.py"))
    assert os.path.exists(os.path.join("app", "items", "models.py"))
    assert os.path.exists(os.path.join("app", "items", "service.py"))
    assert os.path.exists(os.path.join("app", "items", "schemas.py"))

    # Verify app/main.py has registered the router
    with open(os.path.join("app", "main.py"), "r") as f:
        main_content = f.read()
    assert "from app.items.endpoints import router as items_router" in main_content
    assert 'app.include_router(items_router, prefix="/items", tags=["Items"])' in main_content
