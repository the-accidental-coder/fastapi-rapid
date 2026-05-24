# fastapi-rapid

A Django-inspired CLI tool to scaffold FastAPI projects with batteries-included database models, interactive setups, and complete Authentication.

## Features

- **`fastapi-rapid startproject <project_name>`**: Generate a full FastAPI project with support for multiple database clients, ORM configuration, virtual environments, and ready-to-use authentication endpoints.
- **`fastapi-rapid startapp <app_name>`**: Create a new application module (models, service, schemas, endpoints) and auto-register its router.
- **`fastapi-rapid createadmin`**: Instantly seed a superuser directly from the terminal.

## Installation

Install via pip:

```bash
pip install fastapi-rapid
```

## Quick Start

1. Create a new project:
   ```bash
   fastapi-rapid startproject my_project
   ```
2. Follow the interactive prompts to configure:
   - **Virtual Environment**: `poetry`, `uv`, `venv`, or `None`
   - **Database**: `sqlite`, `postgres`, `mysql`, `mongo`, or `None`
   - **DB Client Type**: `sync` or `async`
   - **Auth Scaffolding**: Setup full JWT authentication out of the box.

3. Navigate to the project directory and run your app.
