"""
User Model
Handles all user-related database operations and authentication.
"""

import bcrypt
import jwt
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from app.config import Config
from app.services.database_service import db_service, DatabaseError
from app.utils.logger import Logger
from app.utils.validators import Validators, ValidationError

logger = Logger.get_logger(__name__)


class UserModel:
    """
    User model for authentication and user management operations.
    """

    @staticmethod
    def _hash_password(password: str) -> str:
        """
        Hash a password using bcrypt.

        Args:
            password: Plain text password

        Returns:
            Hashed password string
        """
        salt = bcrypt.gensalt()
        hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
        return hashed.decode('utf-8')

    @staticmethod
    def _verify_password(password: str, hashed_password: str) -> bool:
        """
        Verify a password against its hash.

        Args:
            password: Plain text password
            hashed_password: Hashed password from database

        Returns:
            True if password matches, False otherwise
        """
        try:
            return bcrypt.checkpw(
                password.encode('utf-8'),
                hashed_password.encode('utf-8')
            )
        except Exception as e:
            logger.error(f"Password verification error: {str(e)}")
            return False

    @staticmethod
    def create_user(
        username: str,
        email: str,
        password: str,
        full_name: Optional[str] = None,
        role: str = 'user',
        created_by: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Create a new user.

        Args:
            username: Unique username
            email: User email address
            password: Plain text password (will be hashed)
            full_name: User's full name (optional)
            role: User role ('admin' or 'user')
            created_by: Username of creator (for audit)

        Returns:
            Dictionary with user information

        Raises:
            ValidationError: If validation fails
            DatabaseError: If database operation fails
        """
        try:
            # Validate inputs
            Validators.validate_username(username)
            email = Validators.validate_email_address(email)
            Validators.validate_password(password)

            if role not in ['admin', 'user']:
                raise ValidationError("Role must be 'admin' or 'user'")

            # Check if username already exists
            existing_user = UserModel.get_user_by_username(username)
            if existing_user:
                raise ValidationError(f"Username '{username}' already exists")

            # Check if email already exists
            existing_email = UserModel.get_user_by_email(email)
            if existing_email:
                raise ValidationError(f"Email '{email}' already registered")

            # Hash password
            password_hash = UserModel._hash_password(password)

            # Insert user into database
            query = """
                INSERT INTO Users (Username, Email, PasswordHash, FullName, Role, CreatedBy)
                OUTPUT INSERTED.UserID, INSERTED.Username, INSERTED.Email,
                       INSERTED.FullName, INSERTED.Role, INSERTED.CreatedDate
                VALUES (?, ?, ?, ?, ?, ?)
            """

            result = db_service.execute_query_assistant(
                query,
                params=(username, email, password_hash, full_name, role, created_by),
                fetch_all=False
            )

            if result:
                logger.info(f"✓ User created successfully: {username} ({role})")
                return result[0]
            else:
                raise DatabaseError("Failed to create user: No result returned")

        except ValidationError as e:
            logger.warning(f"User creation validation failed: {str(e)}")
            raise

        except DatabaseError as e:
            logger.error(f"User creation database error: {str(e)}")
            raise

        except Exception as e:
            logger.error(f"Unexpected error creating user: {str(e)}", exc_info=True)
            raise DatabaseError(f"Failed to create user: {str(e)}")

    @staticmethod
    def authenticate_user(username: str, password: str) -> Optional[Dict[str, Any]]:
        """
        Authenticate a user by username and password.

        Args:
            username: Username
            password: Plain text password

        Returns:
            User dictionary if authentication successful, None otherwise
        """
        try:
            # Get user from database
            query = """
                SELECT UserID, Username, Email, PasswordHash, FullName, Role, IsActive
                FROM Users
                WHERE Username = ? AND IsActive = 1
            """

            results = db_service.execute_query_assistant(query, params=(username,), fetch_all=False)

            if not results:
                logger.warning(f"Authentication failed: User not found - {username}")
                return None

            user = results[0]

            # Verify password
            if not UserModel._verify_password(password, user['PasswordHash']):
                logger.warning(f"Authentication failed: Invalid password - {username}")
                return None

            # Update last login time
            UserModel.update_last_login(user['UserID'])

            # Remove password hash from returned data
            user.pop('PasswordHash', None)

            logger.info(f"✓ User authenticated successfully: {username}")
            return user

        except Exception as e:
            logger.error(f"Authentication error: {str(e)}", exc_info=True)
            return None

    @staticmethod
    def generate_token(user: Dict[str, Any]) -> str:
        """
        Generate JWT token for authenticated user.

        Args:
            user: User dictionary containing user information

        Returns:
            JWT token string
        """
        try:
            payload = {
                'user_id': user['UserID'],
                'username': user['Username'],
                'email': user['Email'],
                'role': user['Role'],
                'exp': datetime.utcnow() + timedelta(seconds=Config.JWT_ACCESS_TOKEN_EXPIRES)
            }

            token = jwt.encode(
                payload,
                Config.JWT_SECRET_KEY,
                algorithm='HS256'
            )

            logger.debug(f"Token generated for user: {user['Username']}")
            return token

        except Exception as e:
            logger.error(f"Token generation error: {str(e)}", exc_info=True)
            raise

    @staticmethod
    def get_user_by_id(user_id: int) -> Optional[Dict[str, Any]]:
        """Get user by ID"""
        try:
            query = """
                SELECT UserID, Username, Email, FullName, Role, IsActive,
                       CreatedDate, LastLoginDate
                FROM Users
                WHERE UserID = ?
            """

            results = db_service.execute_query_assistant(query, params=(user_id,), fetch_all=False)
            return results[0] if results else None

        except Exception as e:
            logger.error(f"Error fetching user by ID: {str(e)}")
            return None

    @staticmethod
    def get_user_by_username(username: str) -> Optional[Dict[str, Any]]:
        """Get user by username"""
        try:
            query = """
                SELECT UserID, Username, Email, FullName, Role, IsActive,
                       CreatedDate, LastLoginDate
                FROM Users
                WHERE Username = ?
            """

            results = db_service.execute_query_assistant(query, params=(username,), fetch_all=False)
            return results[0] if results else None

        except Exception as e:
            logger.error(f"Error fetching user by username: {str(e)}")
            return None

    @staticmethod
    def get_user_by_email(email: str) -> Optional[Dict[str, Any]]:
        """Get user by email"""
        try:
            query = """
                SELECT UserID, Username, Email, FullName, Role, IsActive,
                       CreatedDate, LastLoginDate
                FROM Users
                WHERE Email = ?
            """

            results = db_service.execute_query_assistant(query, params=(email,), fetch_all=False)
            return results[0] if results else None

        except Exception as e:
            logger.error(f"Error fetching user by email: {str(e)}")
            return None

    @staticmethod
    def update_last_login(user_id: int) -> None:
        """Update user's last login timestamp"""
        try:
            query = """
                UPDATE Users
                SET LastLoginDate = GETDATE()
                WHERE UserID = ?
            """

            db_service.execute_non_query_assistant(query, params=(user_id,))
            logger.debug(f"Last login updated for user ID: {user_id}")

        except Exception as e:
            logger.error(f"Error updating last login: {str(e)}")

    @staticmethod
    def initialize_default_admin() -> None:
        """
        Create default admin user if no users exist in the database.
        Called during application startup.
        """
        try:
            # Check if any users exist
            count_query = "SELECT COUNT(*) FROM Users"
            count = db_service.execute_scalar_assistant(count_query)

            if count == 0:
                logger.info("No users found. Creating default admin user...")

                UserModel.create_user(
                    username=Config.DEFAULT_ADMIN_USERNAME,
                    email=Config.DEFAULT_ADMIN_EMAIL,
                    password=Config.DEFAULT_ADMIN_PASSWORD,
                    full_name='System Administrator',
                    role='admin',
                    created_by='system'
                )

                logger.warning(
                    f"\n{'='*60}\n"
                    f"  DEFAULT ADMIN USER CREATED\n"
                    f"{'='*60}\n"
                    f"  Username: {Config.DEFAULT_ADMIN_USERNAME}\n"
                    f"  Password: {Config.DEFAULT_ADMIN_PASSWORD}\n"
                    f"{'='*60}\n"
                    f"  ⚠ CHANGE THIS PASSWORD IMMEDIATELY AFTER FIRST LOGIN!\n"
                    f"{'='*60}\n"
                )
            else:
                logger.info(f"Found {count} existing user(s) in database")

        except Exception as e:
            logger.error(f"Error initializing default admin: {str(e)}", exc_info=True)
