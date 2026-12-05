"""
Custom Decorators
Provides reusable decorators for authentication, authorization, and error handling.
"""

import jwt
from functools import wraps
from flask import request, jsonify
from typing import Callable, Any
from app.config import Config
from app.utils.logger import Logger

logger = Logger.get_logger(__name__)


def token_required(f: Callable) -> Callable:
    """
    Decorator to protect routes with JWT authentication.

    Usage:
        @app.route('/protected')
        @token_required
        def protected_route(current_user):
            return jsonify({'message': 'Success', 'user': current_user})
    """
    @wraps(f)
    def decorator(*args, **kwargs) -> Any:
        token = None

        # Check if token is in headers
        if 'Authorization' in request.headers:
            auth_header = request.headers['Authorization']
            try:
                # Expected format: "Bearer <token>"
                token = auth_header.split(" ")[1]
            except IndexError:
                logger.warning("Invalid Authorization header format")
                return jsonify({
                    'success': False,
                    'error': 'Invalid token format. Use: Bearer <token>'
                }), 401

        if not token:
            logger.warning("Authentication attempt without token")
            return jsonify({
                'success': False,
                'error': 'Authentication token is missing'
            }), 401

        try:
            # Decode and verify token
            data = jwt.decode(
                token,
                Config.JWT_SECRET_KEY,
                algorithms=["HS256"]
            )

            # Extract user information from token
            current_user = {
                'user_id': data.get('user_id'),
                'username': data.get('username'),
                'email': data.get('email'),
                'role': data.get('role', 'user')
            }

            logger.debug(f"Token validated for user: {current_user['username']}")

        except jwt.ExpiredSignatureError:
            logger.warning("Expired token used")
            return jsonify({
                'success': False,
                'error': 'Token has expired. Please log in again.'
            }), 401

        except jwt.InvalidTokenError as e:
            logger.warning(f"Invalid token: {str(e)}")
            return jsonify({
                'success': False,
                'error': 'Invalid authentication token'
            }), 401

        except Exception as e:
            logger.error(f"Token validation error: {str(e)}", exc_info=True)
            return jsonify({
                'success': False,
                'error': 'Token validation failed'
            }), 500

        # Pass current_user to the decorated function
        return f(current_user, *args, **kwargs)

    return decorator


def admin_required(f: Callable) -> Callable:
    """
    Decorator to protect routes requiring admin privileges.
    Must be used after @token_required.

    Usage:
        @app.route('/admin')
        @token_required
        @admin_required
        def admin_route(current_user):
            return jsonify({'message': 'Admin access granted'})
    """
    @wraps(f)
    def decorator(current_user, *args, **kwargs) -> Any:
        if current_user.get('role') != 'admin':
            logger.warning(
                f"Unauthorized admin access attempt by user: {current_user.get('username')}"
            )
            return jsonify({
                'success': False,
                'error': 'Admin privileges required'
            }), 403

        logger.debug(f"Admin access granted to: {current_user.get('username')}")
        return f(current_user, *args, **kwargs)

    return decorator


def handle_errors(f: Callable) -> Callable:
    """
    Decorator to catch and handle exceptions in route handlers.

    Usage:
        @app.route('/api/data')
        @handle_errors
        def get_data():
            # Your code here
            return jsonify({'data': result})
    """
    @wraps(f)
    def decorator(*args, **kwargs) -> Any:
        try:
            return f(*args, **kwargs)

        except ValueError as e:
            logger.warning(f"Validation error in {f.__name__}: {str(e)}")
            return jsonify({
                'success': False,
                'error': str(e)
            }), 400

        except PermissionError as e:
            logger.warning(f"Permission denied in {f.__name__}: {str(e)}")
            return jsonify({
                'success': False,
                'error': 'Permission denied'
            }), 403

        except Exception as e:
            logger.error(f"Unexpected error in {f.__name__}: {str(e)}", exc_info=True)
            return jsonify({
                'success': False,
                'error': 'An unexpected error occurred. Please try again later.'
            }), 500

    return decorator


def validate_json(required_fields: list = None):
    """
    Decorator to validate JSON request body.

    Args:
        required_fields: List of required field names

    Usage:
        @app.route('/api/create', methods=['POST'])
        @validate_json(['name', 'email'])
        def create_user():
            data = request.get_json()
            # 'name' and 'email' are guaranteed to be present
    """
    def decorator(f: Callable) -> Callable:
        @wraps(f)
        def wrapper(*args, **kwargs) -> Any:
            # Check if request contains JSON
            if not request.is_json:
                logger.warning(f"Non-JSON request received at {f.__name__}")
                return jsonify({
                    'success': False,
                    'error': 'Request must be JSON'
                }), 400

            # Get JSON data
            try:
                data = request.get_json()
            except Exception as e:
                logger.warning(f"Invalid JSON in request: {str(e)}")
                return jsonify({
                    'success': False,
                    'error': 'Invalid JSON format'
                }), 400

            # Validate required fields
            if required_fields:
                missing_fields = []
                for field in required_fields:
                    if field not in data or data[field] is None or str(data[field]).strip() == '':
                        missing_fields.append(field)

                if missing_fields:
                    logger.warning(f"Missing fields in {f.__name__}: {missing_fields}")
                    return jsonify({
                        'success': False,
                        'error': f"Missing required fields: {', '.join(missing_fields)}"
                    }), 400

            return f(*args, **kwargs)

        return wrapper
    return decorator


def log_request(f: Callable) -> Callable:
    """
    Decorator to log incoming HTTP requests.

    Usage:
        @app.route('/api/endpoint')
        @log_request
        def my_endpoint():
            return jsonify({'status': 'ok'})
    """
    @wraps(f)
    def decorator(*args, **kwargs) -> Any:
        logger.info(
            f"→ {request.method} {request.path} "
            f"from {request.remote_addr} "
            f"| User-Agent: {request.user_agent.string[:50]}"
        )

        response = f(*args, **kwargs)

        logger.info(f"← {request.method} {request.path} completed")

        return response

    return decorator
