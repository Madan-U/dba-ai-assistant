"""
Routes Package
Provides Flask route blueprints for the application.
"""

from app.routes.auth import auth_bp
from app.routes.chat import chat_bp

__all__ = ['auth_bp', 'chat_bp']
