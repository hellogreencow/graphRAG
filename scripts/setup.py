#!/usr/bin/env python3
"""
Setup script for GraphRAG system.
Handles installation, configuration, and initial testing.
"""

import subprocess
import sys
import os
from pathlib import Path


def run_command(command, description):
    """Run a shell command with error handling."""
    print(f"🔧 {description}...")
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(f"✅ {description} completed")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed: {e}")
        print(f"Error output: {e.stderr}")
        return False


def check_python_version():
    """Check if Python version is compatible."""
    version = sys.version_info
    if version.major == 3 and version.minor >= 8:
        print(f"✅ Python {version.major}.{version.minor}.{version.micro} is compatible")
        return True
    else:
        print(f"❌ Python {version.major}.{version.minor}.{version.micro} is not compatible")
        print("   Required: Python 3.8 or higher")
        return False


def install_dependencies():
    """Install Python dependencies."""
    if Path("requirements.txt").exists():
        return run_command("pip install -r requirements.txt", "Installing dependencies")
    else:
        print("❌ requirements.txt not found")
        return False


def create_env_file():
    """Create .env file if it doesn't exist."""
    env_path = Path(".env")
    if env_path.exists():
        print("ℹ️  .env file already exists")
        return True

    print("📝 Creating .env file...")

    env_content = """# Database Configuration
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=password

# LLM Configuration (optional - will use mock if not set)
OPENROUTER_API_KEY=your_openrouter_key_here
OPENROUTER_MODEL=anthropic/claude-3.5-sonnet

# Embedding Configuration (optional)
VOYAGE_API_KEY=your_voyage_key_here

# Application Settings
LOG_LEVEL=INFO
MAX_CONTEXT_NODES=150
MAX_EVIDENCE_NODES=50
GRAPH_DEPTH=2
USE_LOCAL_GRAPH=true
"""

    try:
        with open(env_path, 'w') as f:
            f.write(env_content)
        print("✅ Created .env file with default settings")
        print("   ⚠️  Please edit .env and add your API keys for full functionality")
        return True
    except Exception as e:
        print(f"❌ Failed to create .env file: {e}")
        return False


def run_basic_tests():
    """Run basic functionality tests."""
    print("🧪 Running basic tests...")

    # Test importing modules
    try:
        from mindmap_parser import create_sample_mindmap
        from graph_builder import graph_builder
        print("✅ Module imports successful")
    except ImportError as e:
        print(f"❌ Import failed: {e}")
        return False

    # Test sample mindmap creation
    try:
        sample = create_sample_mindmap()
        print(f"✅ Sample mindmap created: {sample.title}")
    except Exception as e:
        print(f"❌ Sample creation failed: {e}")
        return False

    return True


def show_next_steps():
    """Show user what to do next."""
    print("""
🎉 Setup completed successfully!

📚 Next Steps:

1. CONFIGURE (Optional but recommended)
   Edit .env file and add your API keys:
   - OPENROUTER_API_KEY for LLM queries
   - VOYAGE_API_KEY for embeddings (optional)

2. LOAD SOME DATA
   # Load sample injury rehab mindmap
   python main.py load-sample

   # Or load your own mindmap
   python main.py load-mindmap your_file.json

3. START QUERYING
   python main.py query "What are key injury prevention strategies?"

4. EXPLORE MORE
   python example_usage.py guide    # See all commands
   python example_usage.py example  # Run full example

🔧 Useful Commands:
   python main.py --help           # See all CLI options
   python main.py show-stats       # View graph statistics
   python main.py clear-graph      # Reset everything

📖 Documentation: See README.md for detailed usage
""")


def main():
    """Main setup function."""
    print("🚀 GraphRAG Setup")
    print("=" * 50)

    success = True

    # Check Python version
    if not check_python_version():
        success = False

    # Install dependencies
    if not install_dependencies():
        success = False

    # Create environment file
    if not create_env_file():
        success = False

    # Run basic tests
    if not run_basic_tests():
        success = False

    print("=" * 50)

    if success:
        show_next_steps()
    else:
        print("❌ Setup failed. Please check the errors above.")
        print("💡 You can still run the system with limited functionality (mock LLM)")
        return 1

    return 0


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
