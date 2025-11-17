#!/usr/bin/env python3
"""
MediTrack Setup Script
Automated setup and configuration
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path

def print_header(text):
    """Print formatted header"""
    print("\n" + "="*60)
    print(f"  {text}")
    print("="*60 + "\n")

def run_command(cmd, description):
    """Run shell command with error handling"""
    print(f"⚙️  {description}...")
    try:
        subprocess.run(cmd, shell=True, check=True)
        print(f"✅ {description} - Success\n")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} - Failed")
        print(f"Error: {str(e)}\n")
        return False

def check_python_version():
    """Verify Python version"""
    print_header("Checking Python Version")
    
    version = sys.version_info
    print(f"Python {version.major}.{version.minor}.{version.micro}")
    
    if version.major < 3 or (version.major == 3 and version.minor < 9):
        print("❌ Python 3.9 or higher is required")
        return False
    
    print("✅ Python version OK\n")
    return True

def create_virtual_environment():
    """Create Python virtual environment"""
    print_header("Creating Virtual Environment")
    
    if os.path.exists("venv"):
        print("Virtual environment already exists.")
        response = input("Recreate? (y/n): ")
        if response.lower() == 'y':
            shutil.rmtree("venv")
        else:
            print("Skipping virtual environment creation\n")
            return True
    
    return run_command(
        f"{sys.executable} -m venv venv",
        "Creating virtual environment"
    )

def install_dependencies():
    """Install Python dependencies"""
    print_header("Installing Dependencies")
    
    # Determine pip command based on OS
    if sys.platform == "win32":
        pip_cmd = "venv\\Scripts\\pip"
    else:
        pip_cmd = "venv/bin/pip"
    
    # Upgrade pip
    run_command(
        f"{pip_cmd} install --upgrade pip",
        "Upgrading pip"
    )
    
    # Install requirements
    return run_command(
        f"{pip_cmd} install -r requirements.txt",
        "Installing Python packages (this may take a few minutes)"
    )

def setup_environment_variables():
    """Setup .env file"""
    print_header("Setting Up Environment Variables")
    
    if os.path.exists(".env"):
        print(".env file already exists.")
        response = input("Overwrite? (y/n): ")
        if response.lower() != 'y':
            print("Keeping existing .env file\n")
            return True
    
    shutil.copy(".env.example", ".env")
    print("✅ Created .env file from template")
    print("\n⚠️  IMPORTANT: Edit .env and add your API keys:")
    print("   - OPENAI_API_KEY (required for LLM features)")
    print("   - Or set DEFAULT_LLM_PROVIDER to 'anthropic' or 'google'\n")
    
    return True

def create_data_directories():
    """Create necessary data directories"""
    print_header("Creating Data Directories")
    
    directories = [
        "data/sample_wounds",
        "data/patient_data",
        "data/outputs",
        "models/checkpoints",
        "logs"
    ]
    
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
        print(f"✅ Created: {directory}")
    
    # Create .gitkeep files
    for directory in ["data/outputs", "models/checkpoints"]:
        gitkeep = os.path.join(directory, ".gitkeep")
        Path(gitkeep).touch()
    
    print()
    return True

def generate_sample_data():
    """Generate synthetic wound images"""
    print_header("Generating Sample Data")
    
    response = input("Generate sample wound images for testing? (y/n): ")
    if response.lower() != 'y':
        print("Skipping sample data generation\n")
        return True
    
    # Determine python command
    if sys.platform == "win32":
        python_cmd = "venv\\Scripts\\python"
    else:
        python_cmd = "venv/bin/python"
    
    return run_command(
        f"{python_cmd} src/utils/data_generator.py",
        "Generating synthetic wound images"
    )

def display_next_steps():
    """Show next steps to user"""
    print_header("Setup Complete! 🎉")
    
    print("Next steps:\n")
    
    print("1. Activate virtual environment:")
    if sys.platform == "win32":
        print("   venv\\Scripts\\activate")
    else:
        print("   source venv/bin/activate")
    
    print("\n2. Edit .env file and add your API keys")
    
    print("\n3. Run the application:")
    print("   streamlit run src/app.py")
    
    print("\n4. Or run the Pathway pipeline:")
    print("   python src/pathway_pipeline.py")
    
    print("\n📚 Documentation:")
    print("   - README.md: Full project documentation")
    print("   - docs/: Additional guides and references")
    
    print("\n💡 Quick test:")
    print("   python src/cv_processing.py  # Test CV pipeline")
    
    print("\n🐛 Having issues?")
    print("   - Check logs/ directory for error messages")
    print("   - Verify all dependencies installed: pip list")
    print("   - Ensure Python 3.9+ is being used")
    
    print("\n" + "="*60 + "\n")

def main():
    """Main setup routine"""
    print("\n")
    print("╔════════════════════════════════════════════════════════╗")
    print("║                                                        ║")
    print("║              🏥 MEDITRACK SETUP WIZARD 🏥              ║")
    print("║                                                        ║")
    print("║          AI-Powered Wound Healing Monitor              ║")
    print("║        Hack With Chicago 2.0 - November 2025           ║")
    print("║                                                        ║")
    print("╚════════════════════════════════════════════════════════╝")
    print("\n")
    
    # Check Python version
    if not check_python_version():
        sys.exit(1)
    
    # Create virtual environment
    if not create_virtual_environment():
        print("❌ Setup failed at virtual environment creation")
        sys.exit(1)
    
    # Install dependencies
    if not install_dependencies():
        print("❌ Setup failed at dependency installation")
        sys.exit(1)
    
    # Setup environment variables
    if not setup_environment_variables():
        print("❌ Setup failed at environment variable configuration")
        sys.exit(1)
    
    # Create directories
    if not create_data_directories():
        print("❌ Setup failed at directory creation")
        sys.exit(1)
    
    # Generate sample data
    generate_sample_data()
    
    # Show next steps
    display_next_steps()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  Setup interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n❌ Unexpected error during setup: {str(e)}")
        sys.exit(1)
