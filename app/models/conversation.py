"""
Conversation Model
Handles storing and retrieving conversation history.
"""

import json
from typing import Optional, List, Dict, Any
from datetime import datetime
from app.services.database_service import db_service, DatabaseError
from app.utils.logger import Logger

logger = Logger.get_logger(__name__)


class ConversationModel:
    """
    Model for managing conversation history and AI interactions.
    """

    @staticmethod
    def save_conversation(
        user_id: int,
        session_id: str,
        user_question: str,
        ai_response: Optional[str] = None,
        tools_called: Optional[List[str]] = None,
        execution_time_ms: Optional[int] = None,
        tokens_used: Optional[int] = None,
        status: str = 'completed',
        error_message: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> int:
        """
        Save a conversation entry to the database.

        Args:
            user_id: ID of the user
            session_id: Unique session identifier
            user_question: Question asked by the user
            ai_response: Response from AI (optional, can be updated later)
            tools_called: List of tools that were executed
            execution_time_ms: Execution time in milliseconds
            tokens_used: Number of tokens consumed
            status: Status of the conversation ('pending', 'completed', 'failed')
            error_message: Error message if any
            ip_address: User's IP address
            user_agent: User's browser user agent

        Returns:
            ConversationID of the saved record

        Raises:
            DatabaseError: If save operation fails
        """
        try:
            # Convert tools list to JSON string
            tools_json = json.dumps(tools_called) if tools_called else None

            query = """
                INSERT INTO Conversations (
                    UserID, SessionID, UserQuestion, AIResponse, ToolsCalled,
                    ExecutionTimeMs, TokensUsed, Status, ErrorMessage,
                    IPAddress, UserAgent
                )
                OUTPUT INSERTED.ConversationID
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """

            conversation_id = db_service.execute_scalar_assistant(
                query,
                params=(
                    user_id, session_id, user_question, ai_response, tools_json,
                    execution_time_ms, tokens_used, status, error_message,
                    ip_address, user_agent
                )
            )

            logger.info(f"✓ Conversation saved: ID={conversation_id}, User={user_id}")
            return conversation_id

        except Exception as e:
            logger.error(f"Failed to save conversation: {str(e)}", exc_info=True)
            raise DatabaseError(f"Failed to save conversation: {str(e)}")

    @staticmethod
    def update_conversation_response(
        conversation_id: int,
        ai_response: str,
        tools_called: Optional[List[str]] = None,
        execution_time_ms: Optional[int] = None,
        tokens_used: Optional[int] = None,
        status: str = 'completed',
        error_message: Optional[str] = None
    ) -> None:
        """
        Update an existing conversation with AI response.

        Args:
            conversation_id: ID of the conversation to update
            ai_response: Response from AI
            tools_called: List of tools that were executed
            execution_time_ms: Execution time in milliseconds
            tokens_used: Number of tokens consumed
            status: Status of the conversation
            error_message: Error message if any

        Raises:
            DatabaseError: If update operation fails
        """
        try:
            # Convert tools list to JSON string
            tools_json = json.dumps(tools_called) if tools_called else None

            query = """
                UPDATE Conversations
                SET AIResponse = ?,
                    ToolsCalled = ?,
                    ExecutionTimeMs = ?,
                    TokensUsed = ?,
                    Status = ?,
                    ErrorMessage = ?
                WHERE ConversationID = ?
            """

            db_service.execute_non_query_assistant(
                query,
                params=(
                    ai_response, tools_json, execution_time_ms,
                    tokens_used, status, error_message, conversation_id
                )
            )

            logger.debug(f"Conversation updated: ID={conversation_id}")

        except Exception as e:
            logger.error(f"Failed to update conversation: {str(e)}", exc_info=True)
            raise DatabaseError(f"Failed to update conversation: {str(e)}")

    @staticmethod
    def get_conversation_by_id(conversation_id: int) -> Optional[Dict[str, Any]]:
        """
        Retrieve a conversation by ID.

        Args:
            conversation_id: ID of the conversation

        Returns:
            Conversation dictionary or None if not found
        """
        try:
            query = """
                SELECT ConversationID, UserID, SessionID, UserQuestion, AIResponse,
                       ToolsCalled, ExecutionTimeMs, TokensUsed, Status, ErrorMessage,
                       CreatedDate, IPAddress, UserAgent
                FROM Conversations
                WHERE ConversationID = ?
            """

            results = db_service.execute_query_assistant(
                query,
                params=(conversation_id,),
                fetch_all=False
            )

            if results:
                conversation = results[0]
                # Parse tools JSON
                if conversation['ToolsCalled']:
                    try:
                        conversation['ToolsCalled'] = json.loads(conversation['ToolsCalled'])
                    except:
                        conversation['ToolsCalled'] = []
                return conversation

            return None

        except Exception as e:
            logger.error(f"Failed to retrieve conversation: {str(e)}", exc_info=True)
            return None

    @staticmethod
    def get_user_conversations(
        user_id: int,
        session_id: Optional[str] = None,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """
        Retrieve conversation history for a user.

        Args:
            user_id: ID of the user
            session_id: Optional session ID to filter by
            limit: Maximum number of conversations to retrieve

        Returns:
            List of conversation dictionaries
        """
        try:
            if session_id:
                query = """
                    SELECT TOP (?) ConversationID, SessionID, UserQuestion, AIResponse,
                           ToolsCalled, ExecutionTimeMs, TokensUsed, Status,
                           CreatedDate
                    FROM Conversations
                    WHERE UserID = ? AND SessionID = ?
                    ORDER BY CreatedDate DESC
                """
                params = (limit, user_id, session_id)
            else:
                query = """
                    SELECT TOP (?) ConversationID, SessionID, UserQuestion, AIResponse,
                           ToolsCalled, ExecutionTimeMs, TokensUsed, Status,
                           CreatedDate
                    FROM Conversations
                    WHERE UserID = ?
                    ORDER BY CreatedDate DESC
                """
                params = (limit, user_id)

            results = db_service.execute_query_assistant(query, params=params)

            # Parse tools JSON for each conversation
            for conv in results:
                if conv['ToolsCalled']:
                    try:
                        conv['ToolsCalled'] = json.loads(conv['ToolsCalled'])
                    except:
                        conv['ToolsCalled'] = []

            return results

        except Exception as e:
            logger.error(f"Failed to retrieve user conversations: {str(e)}", exc_info=True)
            return []

    @staticmethod
    def get_session_conversations(session_id: str, limit: int = 20) -> List[Dict[str, Any]]:
        """
        Retrieve all conversations for a specific session.

        Args:
            session_id: Session ID
            limit: Maximum number of conversations

        Returns:
            List of conversation dictionaries ordered by time
        """
        try:
            query = """
                SELECT TOP (?) ConversationID, UserID, UserQuestion, AIResponse,
                       ToolsCalled, ExecutionTimeMs, TokensUsed, Status,
                       CreatedDate
                FROM Conversations
                WHERE SessionID = ?
                ORDER BY CreatedDate ASC
            """

            results = db_service.execute_query_assistant(
                query,
                params=(limit, session_id)
            )

            # Parse tools JSON
            for conv in results:
                if conv['ToolsCalled']:
                    try:
                        conv['ToolsCalled'] = json.loads(conv['ToolsCalled'])
                    except:
                        conv['ToolsCalled'] = []

            return results

        except Exception as e:
            logger.error(f"Failed to retrieve session conversations: {str(e)}", exc_info=True)
            return []

    @staticmethod
    def get_conversation_statistics(user_id: Optional[int] = None) -> Dict[str, Any]:
        """
        Get conversation statistics.

        Args:
            user_id: Optional user ID to filter statistics

        Returns:
            Dictionary with statistics
        """
        try:
            if user_id:
                query = """
                    SELECT
                        COUNT(*) as TotalConversations,
                        SUM(CASE WHEN Status = 'completed' THEN 1 ELSE 0 END) as CompletedCount,
                        SUM(CASE WHEN Status = 'failed' THEN 1 ELSE 0 END) as FailedCount,
                        AVG(ExecutionTimeMs) as AvgExecutionTime,
                        SUM(TokensUsed) as TotalTokens
                    FROM Conversations
                    WHERE UserID = ?
                """
                params = (user_id,)
            else:
                query = """
                    SELECT
                        COUNT(*) as TotalConversations,
                        SUM(CASE WHEN Status = 'completed' THEN 1 ELSE 0 END) as CompletedCount,
                        SUM(CASE WHEN Status = 'failed' THEN 1 ELSE 0 END) as FailedCount,
                        AVG(ExecutionTimeMs) as AvgExecutionTime,
                        SUM(TokensUsed) as TotalTokens
                    FROM Conversations
                """
                params = None

            results = db_service.execute_query_assistant(query, params=params, fetch_all=False)

            return results[0] if results else {}

        except Exception as e:
            logger.error(f"Failed to retrieve statistics: {str(e)}", exc_info=True)
            return {}

    @staticmethod
    def save_audit_log(
        user_id: Optional[int],
        action: str,
        entity_type: Optional[str] = None,
        entity_id: Optional[int] = None,
        description: Optional[str] = None,
        ip_address: Optional[str] = None
    ) -> None:
        """
        Save an audit log entry.

        Args:
            user_id: ID of the user (can be None for system actions)
            action: Action performed (e.g., 'login', 'logout', 'query', 'error')
            entity_type: Type of entity affected (e.g., 'user', 'conversation')
            entity_id: ID of the entity
            description: Description of the action
            ip_address: IP address
        """
        try:
            query = """
                INSERT INTO AuditLogs (UserID, Action, EntityType, EntityID, Description, IPAddress)
                VALUES (?, ?, ?, ?, ?, ?)
            """

            db_service.execute_non_query_assistant(
                query,
                params=(user_id, action, entity_type, entity_id, description, ip_address)
            )

            logger.debug(f"Audit log saved: {action} by user {user_id}")

        except Exception as e:
            logger.error(f"Failed to save audit log: {str(e)}", exc_info=True)
