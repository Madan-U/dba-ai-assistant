"""
Application Configuration Module
Loads and validates all environment variables with proper error handling.
Only Claude (Anthropic) is used as the AI provider.
"""

import os
import sys
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class ConfigurationError(Exception):
    """Custom exception for configuration errors"""
    pass


class Config:
    """
    Application configuration — Claude AI only.
    All values are loaded from the .env file.
    """

    # ── Application ───────────────────────────────────────────
    APP_NAME    = os.getenv('APP_NAME', 'DBA AI Assistant')
    APP_VERSION = os.getenv('APP_VERSION', '1.0.0')
    FLASK_ENV   = os.getenv('FLASK_ENV', 'production')
    DEBUG       = os.getenv('DEBUG', 'False').lower() == 'true'

    # ── Security ──────────────────────────────────────────────
    SECRET_KEY                = os.getenv('SECRET_KEY')
    JWT_SECRET_KEY            = os.getenv('JWT_SECRET_KEY')
    JWT_ACCESS_TOKEN_EXPIRES  = int(os.getenv('JWT_ACCESS_TOKEN_EXPIRES', '3600'))

    # ── Server ────────────────────────────────────────────────
    HOST = os.getenv('HOST', '0.0.0.0')
    PORT = int(os.getenv('PORT', '5000'))

    # ── Inventory Database (Read-Only) ────────────────────────
    INVENTORY_DB_SERVER   = os.getenv('INVENTORY_DB_SERVER')
    INVENTORY_DB_NAME     = os.getenv('INVENTORY_DB_NAME', 'DBA_Inventory')
    INVENTORY_DB_USERNAME = os.getenv('INVENTORY_DB_USERNAME')
    INVENTORY_DB_PASSWORD = os.getenv('INVENTORY_DB_PASSWORD')
    INVENTORY_DB_DRIVER   = os.getenv('INVENTORY_DB_DRIVER', 'ODBC Driver 17 for SQL Server')

    # ── Assistant Database (Read + Write) ─────────────────────
    ASSISTANT_DB_SERVER   = os.getenv('ASSISTANT_DB_SERVER')
    ASSISTANT_DB_NAME     = os.getenv('ASSISTANT_DB_NAME', 'AI_AssistanceDB')
    ASSISTANT_DB_USERNAME = os.getenv('ASSISTANT_DB_USERNAME')
    ASSISTANT_DB_PASSWORD = os.getenv('ASSISTANT_DB_PASSWORD')
    ASSISTANT_DB_DRIVER   = os.getenv('ASSISTANT_DB_DRIVER', 'ODBC Driver 17 for SQL Server')

    # ── Claude AI (Anthropic) ─────────────────────────────────
    AI_PROVIDER      = 'claude'   # Fixed — we only use Claude
    CLAUDE_API_KEY   = os.getenv('CLAUDE_API_KEY')
    CLAUDE_MODEL     = os.getenv('CLAUDE_MODEL', 'claude-sonnet-4-5-20250929')
    CLAUDE_MAX_TOKENS = int(os.getenv('CLAUDE_MAX_TOKENS', '4096'))

    # ── Safety & Performance Limits ───────────────────────────
    MAX_TOOL_ITERATIONS  = int(os.getenv('MAX_TOOL_ITERATIONS', '5'))
    QUERY_TIMEOUT_SECONDS = int(os.getenv('QUERY_TIMEOUT_SECONDS', '30'))
    MAX_RESULTS_PER_QUERY = int(os.getenv('MAX_RESULTS_PER_QUERY', '1000'))
    ENABLE_QUERY_LOGGING  = os.getenv('ENABLE_QUERY_LOGGING', 'True').lower() == 'true'

    # ── Logging ───────────────────────────────────────────────
    LOG_LEVEL        = os.getenv('LOG_LEVEL', 'INFO')
    LOG_FILE         = os.getenv('LOG_FILE', 'logs/app.log')
    LOG_MAX_BYTES    = int(os.getenv('LOG_MAX_BYTES', '10485760'))
    LOG_BACKUP_COUNT = int(os.getenv('LOG_BACKUP_COUNT', '5'))

    # ── Default Admin User ────────────────────────────────────
    DEFAULT_ADMIN_USERNAME = os.getenv('DEFAULT_ADMIN_USERNAME', 'admin')
    DEFAULT_ADMIN_PASSWORD = os.getenv('DEFAULT_ADMIN_PASSWORD')
    DEFAULT_ADMIN_EMAIL    = os.getenv('DEFAULT_ADMIN_EMAIL', 'dba-team@kotak.com')

    # ─────────────────────────────────────────────────────────
    @classmethod
    def validate(cls) -> None:
        """
        Validate all required configuration values on startup.
        Raises ConfigurationError with a clear list of what is missing.
        """
        errors = []

        # Security keys
        if not cls.SECRET_KEY:
            errors.append("SECRET_KEY is missing — generate with: python -c \"import secrets; print(secrets.token_hex(32))\"")
        elif len(cls.SECRET_KEY) < 32:
            errors.append("SECRET_KEY must be at least 32 characters long")

        if not cls.JWT_SECRET_KEY:
            errors.append("JWT_SECRET_KEY is missing — generate with: python -c \"import secrets; print(secrets.token_hex(32))\"")
        elif len(cls.JWT_SECRET_KEY) < 32:
            errors.append("JWT_SECRET_KEY must be at least 32 characters long")

        # Inventory database
        if not cls.INVENTORY_DB_SERVER:
            errors.append("INVENTORY_DB_SERVER is missing")
        if not cls.INVENTORY_DB_USERNAME:
            errors.append("INVENTORY_DB_USERNAME is missing")
        if not cls.INVENTORY_DB_PASSWORD:
            errors.append("INVENTORY_DB_PASSWORD is missing")

        # Assistant database
        if not cls.ASSISTANT_DB_SERVER:
            errors.append("ASSISTANT_DB_SERVER is missing")
        if not cls.ASSISTANT_DB_USERNAME:
            errors.append("ASSISTANT_DB_USERNAME is missing")
        if not cls.ASSISTANT_DB_PASSWORD:
            errors.append("ASSISTANT_DB_PASSWORD is missing")

        # Claude API key
        if not cls.CLAUDE_API_KEY:
            errors.append("CLAUDE_API_KEY is missing — get it from https://console.anthropic.com")
        elif not cls.CLAUDE_API_KEY.startswith('sk-ant-'):
            errors.append("CLAUDE_API_KEY looks invalid — it should start with 'sk-ant-'")

        # Default admin
        if not cls.DEFAULT_ADMIN_PASSWORD:
            errors.append("DEFAULT_ADMIN_PASSWORD is missing")

        if errors:
            error_lines = "\n".join([f"  ✗  {e}" for e in errors])
            raise ConfigurationError(
                f"\n\n{'='*60}\n"
                f"  CONFIGURATION ERRORS — please fix your .env file\n"
                f"{'='*60}\n"
                f"{error_lines}\n"
                f"{'='*60}\n"
                f"  Reference: .env.example\n"
                f"{'='*60}\n"
            )

    @classmethod
    def get_inventory_connection_string(cls) -> str:
        """Build MSSQL connection string for Inventory database"""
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
        """Build MSSQL connection string for Assistant database"""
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
        """Print startup config summary (no sensitive values shown)"""
        print("\n" + "="*60)
        print(f"  {cls.APP_NAME}  v{cls.APP_VERSION}")
        print("="*60)
        print(f"  Environment  : {cls.FLASK_ENV}")
        print(f"  Debug Mode   : {cls.DEBUG}")
        print(f"  Server       : {cls.HOST}:{cls.PORT}")
        print(f"  AI Provider  : Claude (Anthropic)")
        print(f"  Claude Model : {cls.CLAUDE_MODEL}")
        print(f"  Inventory DB : {cls.INVENTORY_DB_SERVER} / {cls.INVENTORY_DB_NAME}")
        print(f"  Assistant DB : {cls.ASSISTANT_DB_SERVER} / {cls.ASSISTANT_DB_NAME}")
        print(f"  Log Level    : {cls.LOG_LEVEL}")
        print(f"  Tool Limit   : {cls.MAX_TOOL_ITERATIONS} iterations")
        print(f"  Query Timeout: {cls.QUERY_TIMEOUT_SECONDS}s")
        print("="*60 + "\n")


# ── Validate on import ────────────────────────────────────────
try:
    Config.validate()
except ConfigurationError as e:
    print(str(e))
    sys.exit(1)
