"""
Authentication Routes
Handles user login, registration, and token management.
"""

from flask import Blueprint, request, jsonify
from app.models.user import UserModel
from app.models.conversation import ConversationModel
from app.utils.decorators import handle_errors, validate_json, log_request
from app.utils.validators import Validators, ValidationError
from app.services.database_service import DatabaseError
from app.utils.logger import Logger

logger = Logger.get_logger(__name__)

# Create Blueprint
auth_bp = Blueprint('auth', __name__, url_prefix='/api/auth')


@auth_bp.route('/login', methods=['POST'])
@log_request
@handle_errors
@validate_json(['username', 'password'])
def login():
    """
    User login endpoint.

    Request Body:
        {
            "username": "user123",
            "password": "SecurePass123!"
        }

    Returns:
        {
            "success": true,
            "token": "jwt_token_here",
            "user": {
                "user_id": 1,
                "username": "user123",
                "email": "user@example.com",
                "role": "user"
            }
        }
    """
    try:
        data = request.get_json()
        username = data.get('username', '').strip()
        password = data.get('password', '')

        # Validate inputs
        if not username or not password:
            return jsonify({
                'success': False,
                'error': 'Username and password are required'
            }), 400

        # Authenticate user
        user = UserModel.authenticate_user(username, password)

        if not user:
            # Log failed login attempt
            ConversationModel.save_audit_log(
                user_id=None,
                action='login_failed',
                description=f"Failed login attempt for username: {username}",
                ip_address=request.remote_addr
            )

            return jsonify({
                'success': False,
                'error': 'Invalid username or password'
            }), 401

        # Generate JWT token
        token = UserModel.generate_token(user)

        # Log successful login
        ConversationModel.save_audit_log(
            user_id=user['UserID'],
            action='login_success',
            description=f"User logged in successfully",
            ip_address=request.remote_addr
        )

        logger.info(f"✓ User logged in: {username}")

        return jsonify({
            'success': True,
            'token': token,
            'user': {
                'user_id': user['UserID'],
                'username': user['Username'],
                'email': user['Email'],
                'role': user['Role'],
                'full_name': user.get('FullName')
            },
            'message': 'Login successful'
        }), 200

    except Exception as e:
        logger.error(f"Login error: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': 'Login failed. Please try again.'
        }), 500


@auth_bp.route('/register', methods=['POST'])
@log_request
@handle_errors
@validate_json(['username', 'email', 'password'])
def register():
    """
    User registration endpoint.

    Request Body:
        {
            "username": "newuser",
            "email": "user@example.com",
            "password": "SecurePass123!",
            "full_name": "John Doe" (optional)
        }

    Returns:
        {
            "success": true,
            "message": "User registered successfully",
            "user": {...}
        }
    """
    try:
        data = request.get_json()

        username = data.get('username', '').strip()
        email = data.get('email', '').strip()
        password = data.get('password', '')
        full_name = data.get('full_name', '').strip() or None

        # Validate inputs
        try:
            Validators.validate_username(username)
            email = Validators.validate_email_address(email)
            Validators.validate_password(password)
        except ValidationError as ve:
            return jsonify({
                'success': False,
                'error': str(ve)
            }), 400

        # Create user
        try:
            user = UserModel.create_user(
                username=username,
                email=email,
                password=password,
                full_name=full_name,
                role='user',  # Default role
                created_by='self'
            )

            # Log user creation
            ConversationModel.save_audit_log(
                user_id=user['UserID'],
                action='user_registered',
                entity_type='user',
                entity_id=user['UserID'],
                description=f"New user registered: {username}",
                ip_address=request.remote_addr
            )

            logger.info(f"✓ New user registered: {username}")

            return jsonify({
                'success': True,
                'message': 'User registered successfully. Please log in.',
                'user': {
                    'username': user['Username'],
                    'email': user['Email']
                }
            }), 201

        except ValidationError as ve:
            return jsonify({
                'success': False,
                'error': str(ve)
            }), 400

        except DatabaseError as de:
            logger.error(f"Database error during registration: {str(de)}")
            return jsonify({
                'success': False,
                'error': 'Registration failed. Please try again.'
            }), 500

    except Exception as e:
        logger.error(f"Registration error: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': 'Registration failed. Please try again.'
        }), 500


@auth_bp.route('/validate', methods=['GET'])
@log_request
@handle_errors
def validate_token():
    """
    Validate JWT token from Authorization header.

    Headers:
        Authorization: Bearer <token>

    Returns:
        {
            "success": true,
            "valid": true,
            "user": {...}
        }
    """
    import jwt
    from app.config import Config

    try:
        # Get token from header
        auth_header = request.headers.get('Authorization')

        if not auth_header:
            return jsonify({
                'success': False,
                'valid': False,
                'error': 'No authorization token provided'
            }), 401

        try:
            token = auth_header.split(" ")[1]
        except IndexError:
            return jsonify({
                'success': False,
                'valid': False,
                'error': 'Invalid token format'
            }), 401

        # Validate token
        try:
            payload = jwt.decode(
                token,
                Config.JWT_SECRET_KEY,
                algorithms=["HS256"]
            )

            user = {
                'user_id': payload.get('user_id'),
                'username': payload.get('username'),
                'email': payload.get('email'),
                'role': payload.get('role')
            }

            return jsonify({
                'success': True,
                'valid': True,
                'user': user
            }), 200

        except jwt.ExpiredSignatureError:
            return jsonify({
                'success': False,
                'valid': False,
                'error': 'Token has expired'
            }), 401

        except jwt.InvalidTokenError:
            return jsonify({
                'success': False,
                'valid': False,
                'error': 'Invalid token'
            }), 401

    except Exception as e:
        logger.error(f"Token validation error: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'valid': False,
            'error': 'Token validation failed'
        }), 500


@auth_bp.route('/health', methods=['GET'])
def health_check():
    """
    Health check endpoint for authentication service.

    Returns:
        {
            "success": true,
            "service": "auth",
            "status": "healthy"
        }
    """
    return jsonify({
        'success': True,
        'service': 'auth',
        'status': 'healthy'
    }), 200
