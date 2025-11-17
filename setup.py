"""Setup script for IP Protection Platform."""
import os
import sys
from pathlib import Path

def create_directories():
    """Create necessary directories."""
    directories = [
        "database/migrations/versions",
        "config",
        "logs",
        "/secure/vault",
        "/secure/storage/files"
    ]
    
    for directory in directories:
        if directory.startswith("/"):
            # Absolute path
            Path(directory).mkdir(parents=True, exist_ok=True)
        else:
            # Relative path
            Path(directory).mkdir(parents=True, exist_ok=True)
        print(f"Created directory: {directory}")


def create_env_file():
    """Create .env file from template if it doesn't exist."""
    env_file = Path(".env")
    if not env_file.exists():
        env_example = Path(".env.example")
        if env_example.exists():
            env_file.write_text(env_example.read_text())
            print("Created .env file from .env.example")
            print("⚠️  Please update .env with your actual configuration values")
        else:
            print("⚠️  .env.example not found. Please create .env manually")


if __name__ == "__main__":
    print("Setting up IP Protection Platform...")
    create_directories()
    create_env_file()
    print("\n✅ Setup complete!")
    print("\nNext steps:")
    print("1. Update .env with your configuration")
    print("2. Run: alembic upgrade head  (to create database tables)")
    print("3. Start your services")

