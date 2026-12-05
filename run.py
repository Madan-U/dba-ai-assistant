"""
Application Entry Point
Starts the Flask application using Waitress WSGI server for Windows.
"""

import os
import sys
from waitress import serve
from app import create_app
from app.config import Config
from app.utils.logger import Logger

# Initialize logger
logger = Logger.get_logger(__name__)


def main():
    """
    Main function to start the application.
    """
    try:
        # Print banner
        print("\n" + "="*70)
        print(f"  {Config.APP_NAME} v{Config.APP_VERSION}")
        print("="*70)
        print(f"  Starting application...")
        print(f"  Environment: {Config.FLASK_ENV}")
        print(f"  AI Provider: {Config.AI_PROVIDER.upper()}")
        print("="*70 + "\n")

        # Create Flask app
        app = create_app()

        # Start server
        logger.info("="*70)
        logger.info(f"  STARTING {Config.APP_NAME}")
        logger.info("="*70)
        logger.info(f"  Server:      Waitress WSGI")
        logger.info(f"  Host:        {Config.HOST}")
        logger.info(f"  Port:        {Config.PORT}")
        logger.info(f"  URL:         http://localhost:{Config.PORT}")
        logger.info(f"  Environment: {Config.FLASK_ENV}")
        logger.info("="*70)
        logger.info("")

        if Config.DEBUG:
            logger.warning("⚠  DEBUG MODE IS ENABLED - NOT FOR PRODUCTION USE")
            logger.info("")

        logger.info("🚀 Application is ready!")
        logger.info(f"   Open your browser and navigate to: http://localhost:{Config.PORT}")
        logger.info("")
        logger.info("Press CTRL+C to stop the server.")
        logger.info("="*70 + "\n")

        # Serve application using Waitress (production-ready for Windows)
        serve(
            app,
            host=Config.HOST,
            port=Config.PORT,
            threads=4,  # Number of worker threads
            channel_timeout=120,  # Timeout for requests
            cleanup_interval=30,  # Clean up closed connections every 30s
            asyncore_use_poll=True  # Better performance on Windows
        )

    except KeyboardInterrupt:
        logger.info("\n" + "="*70)
        logger.info("  SERVER STOPPED BY USER")
        logger.info("="*70 + "\n")
        sys.exit(0)

    except Exception as e:
        logger.error("="*70)
        logger.error("  FATAL ERROR")
        logger.error("="*70)
        logger.error(f"  {str(e)}")
        logger.error("="*70 + "\n", exc_info=True)
        sys.exit(1)


if __name__ == '__main__':
    main()
