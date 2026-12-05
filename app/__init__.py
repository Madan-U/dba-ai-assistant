"""
Flask Application Initialization
Creates and configures the Flask application with all blueprints and services.
"""

import os
from flask import Flask, jsonify, send_from_directory, redirect, url_for
from flask_cors import CORS
from app.config import Config
from app.utils.logger import Logger
from app.models.user import UserModel
from app.services.database_service import db_service

logger = Logger.get_logger(__name__)


def create_app():
    """
    Application factory function.
    Creates and configures the Flask application.

    Returns:
        Configured Flask app instance
    """
    # Create Flask app
    app = Flask(__name__,
                static_folder='../static',
                template_folder='../templates')

    # Load configuration
    app.config['SECRET_KEY'] = Config.SECRET_KEY
    app.config['JSON_SORT_KEYS'] = False

    # Enable CORS
    CORS(app, resources={r"/api/*": {"origins": "*"}})

    # Print configuration summary
    Config.print_summary()

    # ========================================
    # Test Database Connections
    # ========================================
    logger.info("Testing database connections...")
    db_status = db_service.test_connections()

    if not db_status['inventory']:
        logger.error("✗ Failed to connect to Inventory database!")
        logger.warning("Application will start but inventory queries will fail.")

    if not db_status['assistant']:
        logger.error("✗ Failed to connect to Assistant database!")
        logger.warning("Application will start but authentication will fail.")

    # ========================================
    # Initialize Default Admin User
    # ========================================
    if db_status['assistant']:
        try:
            logger.info("Checking default admin user...")
            UserModel.initialize_default_admin()
        except Exception as e:
            logger.error(f"Failed to initialize default admin: {str(e)}")

    # ========================================
    # Register Blueprints
    # ========================================
    from app.routes.auth import auth_bp
    from app.routes.chat import chat_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(chat_bp)

    logger.info("✓ Blueprints registered: auth, chat")

    # ========================================
    # Static Routes for Frontend
    # ========================================
    @app.route('/')
    def index():
        """Serve login page"""
        return send_from_directory(app.template_folder, 'login.html')

    @app.route('/chat')
    def chat():
        """Serve chat page"""
        return send_from_directory(app.template_folder, 'chat.html')

    @app.route('/favicon.ico')
    def favicon():
        """Serve favicon — browsers always auto-request this path"""
        images_dir = os.path.join(app.static_folder, 'images')
        return send_from_directory(
            images_dir,
            'kotak-favicon.png',
            mimetype='image/png'
        )

    # ========================================
    # Health Check Endpoints
    # ========================================
    @app.route('/api/health')
    def health():
        """
        Global health check endpoint.

        Returns:
            {
                "success": true,
                "app_name": "DBA AI Assistant",
                "version": "1.0.0",
                "status": "healthy",
                "database": {
                    "inventory": true,
                    "assistant": true
                },
                "ai_provider": "claude"
            }
        """
        db_status = db_service.test_connections()

        return jsonify({
            'success': True,
            'app_name': Config.APP_NAME,
            'version': Config.APP_VERSION,
            'status': 'healthy' if all(db_status.values()) else 'degraded',
            'database': db_status,
            'ai_provider': Config.AI_PROVIDER
        }), 200

    # ========================================
    # Error Handlers
    # ========================================
    @app.errorhandler(404)
    def not_found(error):
        """Handle 404 errors"""
        return jsonify({
            'success': False,
            'error': 'Resource not found'
        }), 404

    @app.errorhandler(405)
    def method_not_allowed(error):
        """Handle 405 errors"""
        return jsonify({
            'success': False,
            'error': 'Method not allowed'
        }), 405

    @app.errorhandler(500)
    def internal_error(error):
        """Handle 500 errors"""
        logger.error(f"Internal server error: {str(error)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': 'Internal server error'
        }), 500

    logger.info("✓ Flask application initialized successfully")
    logger.info(f"✓ Environment: {Config.FLASK_ENV}")
    logger.info(f"✓ Debug mode: {Config.DEBUG}")

    return app
