"""
Professional Logging Utility
Configures application-wide logging with file rotation and colored console output.
"""

import os
import logging
import colorlog
from logging.handlers import RotatingFileHandler
from app.config import Config


class Logger:
    """
    Centralized logging configuration for the application.
    Provides colored console output and rotating file logs.
    """

    _loggers = {}

    @classmethod
    def get_logger(cls, name: str) -> logging.Logger:
        """
        Get or create a logger instance with the given name.

        Args:
            name: Logger name (usually __name__ from the calling module)

        Returns:
            Configured logger instance
        """
        if name in cls._loggers:
            return cls._loggers[name]

        # Create logger
        logger = logging.getLogger(name)
        logger.setLevel(getattr(logging, Config.LOG_LEVEL.upper(), logging.INFO))
        logger.propagate = False

        # Remove existing handlers to avoid duplicates
        logger.handlers = []

        # ========================================
        # Console Handler (Colored)
        # ========================================
        console_handler = colorlog.StreamHandler()
        console_handler.setLevel(logging.DEBUG)

        console_formatter = colorlog.ColoredFormatter(
            fmt='%(log_color)s%(asctime)s [%(levelname)-8s] %(name)s:%(lineno)d%(reset)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S',
            log_colors={
                'DEBUG': 'cyan',
                'INFO': 'green',
                'WARNING': 'yellow',
                'ERROR': 'red',
                'CRITICAL': 'bold_red',
            }
        )
        console_handler.setFormatter(console_formatter)
        logger.addHandler(console_handler)

        # ========================================
        # File Handler (Rotating)
        # ========================================
        try:
            # Ensure log directory exists
            log_dir = os.path.dirname(Config.LOG_FILE)
            if log_dir and not os.path.exists(log_dir):
                os.makedirs(log_dir)

            file_handler = RotatingFileHandler(
                filename=Config.LOG_FILE,
                maxBytes=Config.LOG_MAX_BYTES,
                backupCount=Config.LOG_BACKUP_COUNT,
                encoding='utf-8'
            )
            file_handler.setLevel(logging.DEBUG)

            file_formatter = logging.Formatter(
                fmt='%(asctime)s [%(levelname)-8s] %(name)s:%(lineno)d - %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            )
            file_handler.setFormatter(file_formatter)
            logger.addHandler(file_handler)

        except Exception as e:
            logger.warning(f"Could not create file handler: {e}")

        # Cache logger
        cls._loggers[name] = logger

        return logger


def log_function_call(logger: logging.Logger):
    """
    Decorator to log function entry and exit with parameters and return values.

    Usage:
        @log_function_call(logger)
        def my_function(arg1, arg2):
            return result
    """
    def decorator(func):
        def wrapper(*args, **kwargs):
            func_name = func.__name__
            logger.debug(f"→ Entering {func_name}() with args={args}, kwargs={kwargs}")
            try:
                result = func(*args, **kwargs)
                logger.debug(f"← Exiting {func_name}() with result={result}")
                return result
            except Exception as e:
                logger.error(f"✗ Error in {func_name}(): {str(e)}", exc_info=True)
                raise
        return wrapper
    return decorator


def log_exception(logger: logging.Logger, message: str = "An error occurred"):
    """
    Decorator to catch and log exceptions from functions.

    Usage:
        @log_exception(logger, "Failed to process data")
        def my_function():
            raise ValueError("Something went wrong")
    """
    def decorator(func):
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                logger.error(f"{message} in {func.__name__}(): {str(e)}", exc_info=True)
                raise
        return wrapper
    return decorator


# Create module-level logger instance
logger = Logger.get_logger(__name__)
