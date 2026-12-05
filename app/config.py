"""
Application Configuration Module
Loads and validates all environment variables with proper error handling.
"""

import os
import sys
from typing import Optional
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class ConfigurationError(Exception):
    """Custom exception for configuration errors"""
    pass


class Config:
    """
    Application configuration class.
    Validates and provides access to all environment variables.
    """

    # ========================================
    # Application Settings
    # ========================================
    APP_NAME = os.getenv('APP_NAME', 'DBA AI Assistant')
    APP_VERSION = os.getenv('APP_VERSION', '1.0.0')
    FLASK_ENV = os.getenv('FLASK_ENV', 'production')
    DEBUG = os.getenv('DEBUG', 'False').lower() == 'true'

    SECRET_KEY = os.getenv('SECRET_KEY')
    JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY')
    JWT_ACCESS_TOKEN_EXPIRES = int(os.getenv('JWT_ACCESS_TOKEN_EXPIRES', '3600'))

    HOST = os.getenv('HOST', '0.0.0.0')
    PORT = int(os.getenv('PORT', '5000'))

    # ========================================
    # Database Configuration: Inventory
    # ========================================
    INVENTORY_DB_SERVER = os.getenv('INVENTORY_DB_SERVER')
    INVENTORY_DB_NAME = os.getenv('INVENTORY_DB_NAME', 'DBA_Inventory')
    INVENTORY_DB_USERNAME = os.getenv('INVENTORY_DB_USERNAME')
    INVENTORY_DB_PASSWORD = os.getenv('INVENTORY_DB_PASSWORD')
    INVENTORY_DB_DRIVER = os.getenv('INVENTORY_DB_DRIVER', 'ODBC Driver 17 for SQL Server')

    # ========================================
    # Database Configuration: Assistant
    # ========================================
    ASSISTANT_DB_SERVER = os.getenv('ASSISTANT_DB_SERVER')
    ASSISTANT_DB_NAME = os.getenv('ASSISTANT_DB_NAME', 'AI_AssistanceDB')
    ASSISTANT_DB_USERNAME = os.getenv('ASSISTANT_DB_USERNAME')
    ASSISTANT_DB_PASSWORD = os.getenv('ASSISTANT_DB_PASSWORD')
    ASSISTANT_DB_DRIVER = os.getenv('ASSISTANT_DB_DRIVER', 'ODBC Driver 17 for SQL Server')

    # ========================================
    # AI Service Configuration
    # ========================================
    AI_PROVIDER = os.getenv('AI_PROVIDER', 'claude').lower()

    # Claude (Anthropic)
    CLAUDE_API_KEY = os.getenv('CLAUDE_API_KEY')
    CLAUDE_MODEL = os.getenv('CLAUDE_MODEL', 'claude-sonnet-4-5-20250929')
    CLAUDE_MAX_TOKENS = int(os.getenv('CLAUDE_MAX_TOKENS', '4096'))

    # OpenAI
    OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
    OPENAI_MODEL = os.getenv('OPENAI_MODEL', 'gpt-4-turbo-preview')
    OPENAI_MAX_TOKENS = int(os.getenv('OPENAI_MAX_TOKENS', '4096'))

    # Azure OpenAI
    AZURE_OPENAI_API_KEY = os.getenv('AZURE_OPENAI_API_KEY')
    AZURE_OPENAI_ENDPOINT = os.getenv('AZURE_OPENAI_ENDPOINT')
    AZURE_OPENAI_DEPLOYMENT = os.getenv('AZURE_OPENAI_DEPLOYMENT')
    AZURE_OPENAI_API_VERSION = os.getenv('AZURE_OPENAI_API_VERSION', '2024-02-15-preview')

    # ========================================
    # Tool Execution Settings
    # ========================================
    MAX_TOOL_ITERATIONS = int(os.getenv('MAX_TOOL_ITERATIONS', '5'))
    QUERY_TIMEOUT_SECONDS = int(os.getenv('QUERY_TIMEOUT_SECONDS', '30'))
    MAX_RESULTS_PER_QUERY = int(os.getenv('MAX_RESULTS_PER_QUERY', '1000'))
    ENABLE_QUERY_LOGGING = os.getenv('ENABLE_QUERY_LOGGING', 'True').lower() == 'true'

    # ========================================
    # Logging Configuration
    # ========================================
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    LOG_FILE = os.getenv('LOG_FILE', 'logs/app.log')
    LOG_MAX_BYTES = int(os.getenv('LOG_MAX_BYTES', '10485760'))  # 10MB
    LOG_BACKUP_COUNT = int(os.getenv('LOG_BACKUP_COUNT', '5'))

    # ========================================
    # Default Admin User
    # ========================================
    DEFAULT_ADMIN_USERNAME = os.getenv('DEFAULT_ADMIN_USERNAME', 'admin')
    DEFAULT_ADMIN_PASSWORD = os.getenv('DEFAULT_ADMIN_PASSWORD')
    DEFAULT_ADMIN_EMAIL = os.getenv('DEFAULT_ADMIN_EMAIL', 'admin@company.com')

    @classmethod
    def validate(cls) -> None:
        """
        Validate all required configuration values.
        Raises ConfigurationError if any required value is missing.
        """
        errors = []

        # Validate security keys
        if not cls.SECRET_KEY:
            errors.append("SECRET_KEY is required in .env file")
        elif len(cls.SECRET_KEY) < 32:
            errors.append("SECRET_KEY must be at least 32 characters long")

        if not cls.JWT_SECRET_KEY:
            errors.append("JWT_SECRET_KEY is required in .env file")
        elif len(cls.JWT_SECRET_KEY) < 32:
            errors.append("JWT_SECRET_KEY must be at least 32 characters long")

        # Validate Inventory Database
        if not cls.INVENTORY_DB_SERVER:
            errors.append("INVENTORY_DB_SERVER is required in .env file")
        if not cls.INVENTORY_DB_USERNAME:
            errors.append("INVENTORY_DB_USERNAME is required in .env file")
        if not cls.INVENTORY_DB_PASSWORD:
            errors.append("INVENTORY_DB_PASSWORD is required in .env file")

        # Validate Assistant Database
        if not cls.ASSISTANT_DB_SERVER:
            errors.append("ASSISTANT_DB_SERVER is required in .env file")
        if not cls.ASSISTANT_DB_USERNAME:
            errors.append("ASSISTANT_DB_USERNAME is required in .env file")
        if not cls.ASSISTANT_DB_PASSWORD:
            errors.append("ASSISTANT_DB_PASSWORD is required in .env file")

        # Validate AI Provider
        if cls.AI_PROVIDER not in ['claude', 'openai', 'azure_openai']:
            errors.append(f"Invalid AI_PROVIDER: {cls.AI_PROVIDER}. Must be: claude, openai, or azure_openai")

        # Validate AI credentials based on provider
        if cls.AI_PROVIDER == 'claude':
            if not cls.CLAUDE_API_KEY:
                errors.append("CLAUDE_API_KEY is required when AI_PROVIDER=claude")
        elif cls.AI_PROVIDER == 'openai':
            if not cls.OPENAI_API_KEY:
                errors.append("OPENAI_API_KEY is required when AI_PROVIDER=openai")
        elif cls.AI_PROVIDER == 'azure_openai':
            if not cls.AZURE_OPENAI_API_KEY:
                errors.append("AZURE_OPENAI_API_KEY is required when AI_PROVIDER=azure_openai")
            if not cls.AZURE_OPENAI_ENDPOINT:
                errors.append("AZURE_OPENAI_ENDPOINT is required when AI_PROVIDER=azure_openai")
            if not cls.AZURE_OPENAI_DEPLOYMENT:
                errors.append("AZURE_OPENAI_DEPLOYMENT is required when AI_PROVIDER=azure_openai")

        # Validate default admin credentials
        if not cls.DEFAULT_ADMIN_PASSWORD:
            errors.append("DEFAULT_ADMIN_PASSWORD is required in .env file")

        # If there are any errors, raise exception
        if errors:
            error_message = "\n".join([f"  - {error}" for error in errors])
            raise ConfigurationError(
                f"\n\nConfiguration Errors:\n{error_message}\n\n"
                f"Please check your .env file and ensure all required values are set.\n"
                f"See .env.example for reference.\n"
            )

    @classmethod
    def get_inventory_connection_string(cls) -> str:
        """Build and return Inventory database connection string"""
        return (
            f"DRIVER={{{cls.INVENTORY_DB_DRIVER}}};"
            f"SERVER={cls.INVENTORY_DB_SERVER};"
            f"DATABASE={cls.INVENTORY_DB_NAME};"
            f"UID={cls.INVENTORY_DB_USERNAME};"
            f"PWD={cls.INVENTORY_DB_PASSWORD};"
            f"TrustServerCertificate=yes;"
        )

    @classmethod
    def get_assistant_connection_string(cls) -> str:
        """Build and return Assistant database connection string"""
        return (
            f"DRIVER={{{cls.ASSISTANT_DB_DRIVER}}};"
            f"SERVER={cls.ASSISTANT_DB_SERVER};"
            f"DATABASE={cls.ASSISTANT_DB_NAME};"
            f"UID={cls.ASSISTANT_DB_USERNAME};"
            f"PWD={cls.ASSISTANT_DB_PASSWORD};"
            f"TrustServerCertificate=yes;"
        )

    @classmethod
    def print_summary(cls) -> None:
        """Print configuration summary (without sensitive data)"""
        print("\n" + "="*60)
        print(f"  {cls.APP_NAME} v{cls.APP_VERSION}")
        print("="*60)
        print(f"Environment:         {cls.FLASK_ENV}")
        print(f"Debug Mode:          {cls.DEBUG}")
        print(f"Host:                {cls.HOST}:{cls.PORT}")
        print(f"AI Provider:         {cls.AI_PROVIDER.upper()}")
        print(f"Inventory DB:        {cls.INVENTORY_DB_SERVER}/{cls.INVENTORY_DB_NAME}")
        print(f"Assistant DB:        {cls.ASSISTANT_DB_SERVER}/{cls.ASSISTANT_DB_NAME}")
        print(f"Log Level:           {cls.LOG_LEVEL}")
        print(f"Max Tool Iterations: {cls.MAX_TOOL_ITERATIONS}")
        print(f"Query Timeout:       {cls.QUERY_TIMEOUT_SECONDS}s")
        print("="*60 + "\n")


# Validate configuration on import
try:
    Config.validate()
except ConfigurationError as e:
    print(f"\n{'='*60}")
    print("CONFIGURATION ERROR")
    print('='*60)
    print(str(e))
    print('='*60 + "\n")
    sys.exit(1)
