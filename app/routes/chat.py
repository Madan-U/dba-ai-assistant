"""
Chat Routes
Handles AI chat interactions, tool calling, and conversation history.
"""

import uuid
from flask import Blueprint, request, jsonify
from app.models.conversation import ConversationModel
from app.services.ai_service import ai_service
from app.tools.inventory_tools import InventoryTools, INVENTORY_TOOL_DEFINITIONS
from app.utils.decorators import token_required, handle_errors, validate_json, log_request
from app.utils.logger import Logger
from app.config import Config

logger = Logger.get_logger(__name__)

# Create Blueprint
chat_bp = Blueprint('chat', __name__, url_prefix='/api/chat')

# Register inventory tools with AI service
ai_service.register_tools({
    'list_mssql_servers': InventoryTools.list_mssql_servers,
    'search_servers_by_name': InventoryTools.search_servers_by_name,
    'get_server_details': InventoryTools.get_server_details,
    'get_inventory_summary': InventoryTools.get_inventory_summary,
    'get_servers_by_environment': InventoryTools.get_servers_by_environment,
    'get_critical_servers': InventoryTools.get_critical_servers,
})

logger.info("✓ Inventory tools registered with AI service")


@chat_bp.route('/message', methods=['POST'])
@log_request
@token_required
@handle_errors
@validate_json(['message'])
def send_message(current_user):
    """
    Send a message to AI and get response with tool calling.

    Headers:
        Authorization: Bearer <token>

    Request Body:
        {
            "message": "Show me all production SQL servers",
            "session_id": "optional-session-id"
        }

    Returns:
        {
            "success": true,
            "response": "AI response here",
            "tools_called": ["tool1", "tool2"],
            "conversation_id": 123,
            "execution_time_ms": 1500,
            "tokens_used": 450
        }
    """
    try:
        data = request.get_json()
        user_message = data.get('message', '').strip()
        session_id = data.get('session_id') or str(uuid.uuid4())

        if not user_message:
            return jsonify({
                'success': False,
                'error': 'Message is required'
            }), 400

        logger.info(f"Processing message from user: {current_user['username']}")
        logger.debug(f"Message: {user_message[:100]}...")

        # Get conversation history for this session (optional)
        conversation_history = []
        if data.get('include_history', False):
            history = ConversationModel.get_session_conversations(
                session_id=session_id,
                limit=5  # Last 5 messages for context
            )

            for conv in history:
                if conv['UserQuestion']:
                    conversation_history.append({
                        'role': 'user',
                        'content': conv['UserQuestion']
                    })
                if conv['AIResponse']:
                    conversation_history.append({
                        'role': 'assistant',
                        'content': conv['AIResponse']
                    })

        # Save user question to database (pending status)
        conversation_id = ConversationModel.save_conversation(
            user_id=current_user['user_id'],
            session_id=session_id,
            user_question=user_message,
            status='pending',
            ip_address=request.remote_addr,
            user_agent=request.user_agent.string
        )

        try:
            # Call AI service with tool definitions
            ai_response = ai_service.chat(
                user_message=user_message,
                conversation_history=conversation_history,
                tool_definitions=INVENTORY_TOOL_DEFINITIONS,
                max_iterations=Config.MAX_TOOL_ITERATIONS
            )

            # Update conversation with AI response
            ConversationModel.update_conversation_response(
                conversation_id=conversation_id,
                ai_response=ai_response.get('response', ''),
                tools_called=[tool['name'] for tool in ai_response.get('tools_called', [])],
                execution_time_ms=ai_response.get('execution_time_ms'),
                tokens_used=ai_response.get('tokens_used'),
                status='completed'
            )

            logger.info(
                f"✓ Message processed: conversation_id={conversation_id}, "
                f"tools={len(ai_response.get('tools_called', []))}, "
                f"time={ai_response.get('execution_time_ms')}ms"
            )

            return jsonify({
                'success': True,
                'response': ai_response.get('response', ''),
                'tools_called': [tool['name'] for tool in ai_response.get('tools_called', [])],
                'tools_detail': ai_response.get('tools_called', []),
                'conversation_id': conversation_id,
                'session_id': session_id,
                'execution_time_ms': ai_response.get('execution_time_ms'),
                'tokens_used': ai_response.get('tokens_used')
            }), 200

        except Exception as ai_error:
            # Update conversation with error
            ConversationModel.update_conversation_response(
                conversation_id=conversation_id,
                ai_response=None,
                status='failed',
                error_message=str(ai_error)
            )

            logger.error(f"AI processing error: {str(ai_error)}", exc_info=True)

            return jsonify({
                'success': False,
                'error': 'Failed to process your message. Please try again.',
                'conversation_id': conversation_id
            }), 500

    except Exception as e:
        logger.error(f"Chat message error: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': 'An error occurred while processing your request.'
        }), 500


@chat_bp.route('/history', methods=['GET'])
@log_request
@token_required
@handle_errors
def get_history(current_user):
    """
    Get conversation history for current user.

    Headers:
        Authorization: Bearer <token>

    Query Parameters:
        session_id: Optional session ID to filter
        limit: Maximum number of conversations (default: 50)

    Returns:
        {
            "success": true,
            "conversations": [...],
            "count": 10
        }
    """
    try:
        session_id = request.args.get('session_id')
        limit = int(request.args.get('limit', 50))

        # Cap limit
        limit = min(limit, 100)

        conversations = ConversationModel.get_user_conversations(
            user_id=current_user['user_id'],
            session_id=session_id,
            limit=limit
        )

        logger.info(f"Retrieved {len(conversations)} conversations for user: {current_user['username']}")

        return jsonify({
            'success': True,
            'conversations': conversations,
            'count': len(conversations)
        }), 200

    except Exception as e:
        logger.error(f"Get history error: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': 'Failed to retrieve conversation history'
        }), 500


@chat_bp.route('/statistics', methods=['GET'])
@log_request
@token_required
@handle_errors
def get_statistics(current_user):
    """
    Get conversation statistics for current user.

    Headers:
        Authorization: Bearer <token>

    Returns:
        {
            "success": true,
            "statistics": {
                "TotalConversations": 150,
                "CompletedCount": 145,
                "FailedCount": 5,
                "AvgExecutionTime": 1250.5,
                "TotalTokens": 45000
            }
        }
    """
    try:
        stats = ConversationModel.get_conversation_statistics(
            user_id=current_user['user_id']
        )

        return jsonify({
            'success': True,
            'statistics': stats
        }), 200

    except Exception as e:
        logger.error(f"Get statistics error: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': 'Failed to retrieve statistics'
        }), 500


@chat_bp.route('/health', methods=['GET'])
def health_check():
    """
    Health check endpoint for chat service.

    Returns:
        {
            "success": true,
            "service": "chat",
            "status": "healthy",
            "ai_provider": "claude"
        }
    """
    return jsonify({
        'success': True,
        'service': 'chat',
        'status': 'healthy',
        'ai_provider': Config.AI_PROVIDER
    }), 200
