#!/usr/bin/env python3
"""
YouTube Automation Pipeline - Main Entry Point
"""

import sys
import argparse
import json
from datetime import datetime
from pathlib import Path
from loguru import logger

# Add src to path
sys.path.append(str(Path(__file__).parent / "src"))

from src.core.pipeline_orchestrator import PipelineOrchestrator
from src.core.config_manager import config


def setup_logging():
    """Setup logging configuration."""
    # Remove default logger
    logger.remove()
    
    # Add console logging
    logger.add(
        sys.stdout,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        level="INFO"
    )
    
    # Add file logging
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    
    logger.add(
        log_dir / "youtube_automation.log",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
        level="DEBUG",
        rotation="1 week",
        retention="1 month"
    )


def run_pipeline(args):
    """Run the automation pipeline."""
    try:
        logger.info("Starting YouTube Automation Pipeline")
        
        # Initialize orchestrator
        orchestrator = PipelineOrchestrator()
        
        # Validate configuration
        if args.validate:
            logger.info("Validating configuration...")
            validation = orchestrator.validate_configuration()
            
            if not validation["is_valid"]:
                logger.error("Configuration validation failed:")
                for issue in validation.get("issues", []):
                    logger.error(f"  - {issue}")
                for warning in validation.get("warnings", []):
                    logger.warning(f"  - {warning}")
                return False
            else:
                logger.info("Configuration validation passed")
        
        # Check pipeline status
        if args.status:
            logger.info("Checking pipeline status...")
            status = orchestrator.get_pipeline_status()
            
            print("\n" + "="*50)
            print("PIPELINE STATUS")
            print("="*50)
            print(f"Overall Status: {status['overall_status'].upper()}")
            print(f"Timestamp: {status['timestamp']}")
            print("\nComponents:")
            
            for name, component in status["components"].items():
                status_icon = "✅" if component["status"] == "ready" else "❌"
                print(f"  {status_icon} {name.replace('_', ' ').title()}: {component['status']}")
            
            print("\nConfiguration:")
            for key, value in status["configuration"].items():
                print(f"  {key.replace('_', ' ').title()}: {value}")
            
            print("="*50)
            return True
        
        # Check if pipeline is ready
        if not orchestrator.is_ready():
            logger.error("Pipeline is not ready. Check configuration and API keys.")
            return False
        
        # Run the pipeline
        if args.daily:
            logger.info("Running daily automation workflow...")
            results = orchestrator.run_daily_automation()
        else:
            logger.info(f"Running pipeline for {args.videos} videos...")
            results = orchestrator.run_full_pipeline(
                num_videos=args.videos,
                auto_upload=args.upload,
                quality_check=args.quality_check
            )
        
        # Display results
        print("\n" + "="*50)
        print("PIPELINE RESULTS")
        print("="*50)
        
        if results.get("videos_created"):
            print(f"✅ Videos Created: {len(results['videos_created'])}")
            for i, video in enumerate(results["videos_created"], 1):
                print(f"  {i}. {video.get('metadata', {}).get('title', 'Unknown')}")
                print(f"     Video: {video.get('video_path', 'N/A')}")
                print(f"     Thumbnail: {video.get('thumbnail_path', 'N/A')}")
        else:
            print("❌ No videos were created")
        
        if results.get("errors"):
            print(f"\n❌ Errors ({len(results['errors'])}):")
            for error in results["errors"]:
                print(f"  - {error}")
        
        if results.get("warnings"):
            print(f"\n⚠️  Warnings ({len(results['warnings'])}):")
            for warning in results["warnings"]:
                print(f"  - {warning}")
        
        execution_time = results.get("execution_time_seconds", 0)
        print(f"\n⏱️  Execution Time: {execution_time:.2f} seconds")
        print("="*50)
        
        return True
        
    except Exception as e:
        logger.error(f"Pipeline execution failed: {e}")
        return False


def run_cleanup(args):
    """Run cleanup operations."""
    try:
        logger.info("Running cleanup operations...")
        
        orchestrator = PipelineOrchestrator()
        cleanup_results = orchestrator.cleanup_old_files(args.days)
        
        print("\n" + "="*50)
        print("CLEANUP RESULTS")
        print("="*50)
        
        total_cleaned = 0
        for file_type, count in cleanup_results.items():
            if count > 0:
                print(f"✅ {file_type.replace('_', ' ').title()}: {count} files")
                total_cleaned += count
        
        if total_cleaned == 0:
            print("No files were cleaned up")
        else:
            print(f"\nTotal files cleaned: {total_cleaned}")
        
        print("="*50)
        return True
        
    except Exception as e:
        logger.error(f"Cleanup failed: {e}")
        return False


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="YouTube Automation Pipeline",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py --daily                    # Run daily automation
  python main.py --videos 3 --upload       # Create 3 videos and upload them
  python main.py --status                   # Check pipeline status
  python main.py --validate                 # Validate configuration
  python main.py --cleanup --days 7         # Clean up files older than 7 days
        """
    )
    
    # Main action arguments
    parser.add_argument("--daily", action="store_true", help="Run daily automation workflow")
    parser.add_argument("--videos", type=int, default=1, help="Number of videos to create (default: 1)")
    parser.add_argument("--upload", action="store_true", help="Automatically upload videos to YouTube")
    parser.add_argument("--no-quality-check", action="store_true", help="Skip quality checks")
    
    # Utility arguments
    parser.add_argument("--status", action="store_true", help="Check pipeline status")
    parser.add_argument("--validate", action="store_true", help="Validate configuration")
    parser.add_argument("--cleanup", action="store_true", help="Clean up old files")
    parser.add_argument("--days", type=int, default=30, help="Days to keep files (default: 30)")
    
    # Configuration arguments
    parser.add_argument("--config", type=str, help="Path to configuration file")
    parser.add_argument("--verbose", "-v", action="store_true", help="Enable verbose logging")
    
    args = parser.parse_args()
    
    # Setup logging
    setup_logging()
    
    if args.verbose:
        logger.remove()
        logger.add(sys.stdout, level="DEBUG")
    
    # Load custom config if provided
    if args.config:
        config.config_path = Path(args.config)
        config._load_config()
    
    # Determine action
    if args.cleanup:
        success = run_cleanup(args)
    else:
        success = run_pipeline(args)
    
    # Exit with appropriate code
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
