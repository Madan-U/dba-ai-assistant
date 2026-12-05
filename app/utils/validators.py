"""
Input Validation Utilities
Provides comprehensive validation functions for user inputs.
"""

import re
from typing import Any, Dict, List, Optional
from email_validator import validate_email, EmailNotValidError


class ValidationError(Exception):
    """Custom exception for validation errors"""
    pass


class Validators:
    """Collection of validation methods for user inputs"""

    @staticmethod
    def validate_username(username: str) -> None:
        """
        Validate username format.

        Rules:
        - 3-50 characters
        - Alphanumeric, underscore, and hyphen only
        - Must start with a letter

        Raises:
            ValidationError: If validation fails
        """
        if not username:
            raise ValidationError("Username is required")

        if len(username) < 3 or len(username) > 50:
            raise ValidationError("Username must be between 3 and 50 characters")

        if not re.match(r'^[a-zA-Z][a-zA-Z0-9_-]*$', username):
            raise ValidationError(
                "Username must start with a letter and contain only "
                "letters, numbers, underscores, and hyphens"
            )

    @staticmethod
    def validate_password(password: str) -> None:
        """
        Validate password strength.

        Rules:
        - At least 8 characters
        - Contains uppercase letter
        - Contains lowercase letter
        - Contains number
        - Contains special character

        Raises:
            ValidationError: If validation fails
        """
        if not password:
            raise ValidationError("Password is required")

        if len(password) < 8:
            raise ValidationError("Password must be at least 8 characters long")

        if not re.search(r'[A-Z]', password):
            raise ValidationError("Password must contain at least one uppercase letter")

        if not re.search(r'[a-z]', password):
            raise ValidationError("Password must contain at least one lowercase letter")

        if not re.search(r'\d', password):
            raise ValidationError("Password must contain at least one number")

        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
            raise ValidationError("Password must contain at least one special character")

    @staticmethod
    def validate_email_address(email: str) -> str:
        """
        Validate email address format.

        Args:
            email: Email address to validate

        Returns:
            Normalized email address

        Raises:
            ValidationError: If validation fails
        """
        if not email:
            raise ValidationError("Email is required")

        try:
            # Validate and normalize email
            valid = validate_email(email)
            return valid.email
        except EmailNotValidError as e:
            raise ValidationError(f"Invalid email address: {str(e)}")

    @staticmethod
    def validate_string_length(
        value: str,
        field_name: str,
        min_length: int = 1,
        max_length: int = 1000
    ) -> None:
        """
        Validate string length.

        Args:
            value: String to validate
            field_name: Name of the field (for error messages)
            min_length: Minimum allowed length
            max_length: Maximum allowed length

        Raises:
            ValidationError: If validation fails
        """
        if not value:
            raise ValidationError(f"{field_name} is required")

        if len(value) < min_length:
            raise ValidationError(f"{field_name} must be at least {min_length} characters")

        if len(value) > max_length:
            raise ValidationError(f"{field_name} must not exceed {max_length} characters")

    @staticmethod
    def validate_integer_range(
        value: Any,
        field_name: str,
        min_value: Optional[int] = None,
        max_value: Optional[int] = None
    ) -> int:
        """
        Validate integer value and range.

        Args:
            value: Value to validate
            field_name: Name of the field (for error messages)
            min_value: Minimum allowed value (optional)
            max_value: Maximum allowed value (optional)

        Returns:
            Validated integer value

        Raises:
            ValidationError: If validation fails
        """
        try:
            int_value = int(value)
        except (TypeError, ValueError):
            raise ValidationError(f"{field_name} must be a valid integer")

        if min_value is not None and int_value < min_value:
            raise ValidationError(f"{field_name} must be at least {min_value}")

        if max_value is not None and int_value > max_value:
            raise ValidationError(f"{field_name} must not exceed {max_value}")

        return int_value

    @staticmethod
    def validate_required_fields(data: Dict[str, Any], required_fields: List[str]) -> None:
        """
        Validate that all required fields are present in a dictionary.

        Args:
            data: Dictionary to validate
            required_fields: List of required field names

        Raises:
            ValidationError: If any required field is missing
        """
        missing_fields = []

        for field in required_fields:
            if field not in data or data[field] is None or str(data[field]).strip() == '':
                missing_fields.append(field)

        if missing_fields:
            raise ValidationError(f"Missing required fields: {', '.join(missing_fields)}")

    @staticmethod
    def sanitize_sql_input(value: str) -> str:
        """
        Sanitize input to prevent SQL injection.
        Note: This is a secondary defense. Always use parameterized queries.

        Args:
            value: Input string to sanitize

        Returns:
            Sanitized string
        """
        if not value:
            return value

        # Remove potentially dangerous characters
        dangerous_patterns = [
            r'--',  # SQL comments
            r';',   # SQL statement separator
            r'\bEXEC\b',
            r'\bEXECUTE\b',
            r'\bDROP\b',
            r'\bDELETE\b',
            r'\bINSERT\b',
            r'\bUPDATE\b',
            r'\bCREATE\b',
            r'\bALTER\b',
            r'\bTRUNCATE\b',
            r'xp_',  # Extended stored procedures
        ]

        sanitized = value
        for pattern in dangerous_patterns:
            sanitized = re.sub(pattern, '', sanitized, flags=re.IGNORECASE)

        return sanitized.strip()

    @staticmethod
    def validate_session_id(session_id: str) -> None:
        """
        Validate session ID format.

        Args:
            session_id: Session ID to validate

        Raises:
            ValidationError: If validation fails
        """
        if not session_id:
            raise ValidationError("Session ID is required")

        if not re.match(r'^[a-zA-Z0-9_-]{10,100}$', session_id):
            raise ValidationError("Invalid session ID format")
