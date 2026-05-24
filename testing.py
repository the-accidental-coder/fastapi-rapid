import os
import sys
from unittest.mock import patch

# Add package directory to path
sys.path.insert(0, "/home/somnath-chakraborty/Desktop/fastapi-test/fastapi-boilerplate")

from fastapi_rapid.commands.startproject import run_startproject
from fastapi_rapid.commands.startapp import run_startapp

@patch("questionary.select")
@patch("questionary.confirm")
def generate_demo(mock_confirm, mock_select):
    # Mocking prompt returns:
    # 1. Virtual Env Manager -> None (we will run pip install manually)
    # 2. Database -> sqlite
    # 3. Auth -> True (enable pre-configured auth)
    mock_select.return_value.ask.side_effect = ["None", "sqlite"]
    mock_confirm.return_value.ask.return_value = True

    demo_dir = "demo_project-1"
    if os.path.exists(demo_dir):
        import shutil
        shutil.rmtree(demo_dir)
        
    print("Scaffolding demo_project...")
    run_startproject(demo_dir)

    print("Entering demo_project...")
    os.chdir(demo_dir)

    print("Scaffolding new app 'products' inside demo_project...")
    run_startapp("products")
    print("Demo project successfully generated!")

if __name__ == "__main__":
    generate_demo()
