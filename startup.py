"""
Application startup script with configuration validation.
"""

import sys
import os
import logging
from pathlib import Path

# Add the current directory to Python path
sys.path.insert(0, str(Path(__file__).parent))

from config.validation import perform_startup_checks, validate_environment_file
from utils.logging_config import setup_logging


def main():
    """Main startup function with comprehensive validation."""
    print("🚀 Starting Document Processing Application...")
    print("=" * 60)
    
    # Setup basic logging for startup
    setup_logging()
    logger = logging.getLogger(__name__)
    
    try:
        # Step 1: Validate environment file
        print("📋 Step 1: Validating environment configuration...")
        env_valid, env_issues = validate_environment_file()
        
        if not env_valid:
            print("❌ Environment validation failed:")
            for issue in env_issues:
                print(f"   • {issue}")
            print("\n💡 Please check your .env file and ensure all required variables are set.")
            print("   You can copy .env.example to .env and fill in your values.")
            return False
        
        print("✅ Environment file validation passed")
        
        # Step 2: Perform comprehensive startup checks
        print("\n🔍 Step 2: Performing comprehensive startup checks...")
        
        if not perform_startup_checks():
            print("❌ Startup checks failed. Please fix the issues above.")
            return False
        
        print("✅ All startup checks passed")
        
        # Step 3: Import and run the main application
        print("\n🎯 Step 3: Starting Streamlit application...")
        
        try:
            from app import DocumentProcessingApp
            
            # Create and run the application
            app = DocumentProcessingApp()
            app.run()
            
        except ImportError as e:
            logger.error(f"Failed to import application: {str(e)}")
            print(f"❌ Failed to import application: {str(e)}")
            print("   Please ensure all dependencies are installed.")
            return False
        
        except Exception as e:
            logger.error(f"Application startup failed: {str(e)}")
            print(f"❌ Application startup failed: {str(e)}")
            return False
    
    except KeyboardInterrupt:
        print("\n⏹️  Application startup interrupted by user")
        return False
    
    except Exception as e:
        logger.error(f"Unexpected error during startup: {str(e)}")
        print(f"❌ Unexpected error during startup: {str(e)}")
        return False
    
    return True


def check_environment():
    """Quick environment check without starting the app."""
    print("🔍 Environment Check")
    print("=" * 30)
    
    # Check environment file
    env_valid, env_issues = validate_environment_file()
    
    if env_valid:
        print("✅ Environment file: OK")
    else:
        print("❌ Environment file: Issues found")
        for issue in env_issues:
            print(f"   • {issue}")
    
    # Check configuration
    try:
        from config.validation import ConfigurationValidator
        
        validator = ConfigurationValidator()
        is_valid, errors, warnings = validator.validate_all()
        
        if is_valid and not warnings:
            print("✅ Configuration: OK")
        elif is_valid:
            print("⚠️  Configuration: OK with warnings")
            for warning in warnings:
                print(f"   • {warning}")
        else:
            print("❌ Configuration: Errors found")
            for error in errors:
                print(f"   • {error}")
    
    except Exception as e:
        print(f"❌ Configuration check failed: {str(e)}")
    
    print("\n" + "=" * 30)


def show_system_info():
    """Show system information for debugging."""
    try:
        from config.validation import ConfigurationValidator
        
        validator = ConfigurationValidator()
        system_info = validator.get_system_info()
        
        print("🖥️  System Information")
        print("=" * 40)
        print(f"Python Version: {system_info['python_version']}")
        print(f"Platform: {system_info['platform']}")
        print(f"Working Directory: {system_info['working_directory']}")
        
        print("\n📋 Environment Variables:")
        for key, value in system_info['environment_variables'].items():
            print(f"   {key}: {value}")
        
        print("\n⚙️  Settings:")
        for key, value in system_info['settings'].items():
            if len(str(value)) > 50:
                value = str(value)[:47] + "..."
            print(f"   {key}: {value}")
        
        print("=" * 40)
    
    except Exception as e:
        print(f"❌ Failed to get system info: {str(e)}")


if __name__ == "__main__":
    # Parse command line arguments
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        
        if command == "check":
            check_environment()
        elif command == "info":
            show_system_info()
        elif command == "help":
            print("Document Processing App Startup Script")
            print("")
            print("Usage:")
            print("  python startup.py          # Start the application")
            print("  python startup.py check    # Check environment only")
            print("  python startup.py info     # Show system information")
            print("  python startup.py help     # Show this help")
        else:
            print(f"Unknown command: {command}")
            print("Use 'python startup.py help' for usage information")
    else:
        # Default: start the application
        success = main()
        sys.exit(0 if success else 1)