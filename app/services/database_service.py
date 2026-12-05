"""
Database Service
Handles all database connections and operations with proper error handling.
"""

import pyodbc
from typing import List, Dict, Any, Optional, Tuple
from contextlib import contextmanager
from app.config import Config
from app.utils.logger import Logger

logger = Logger.get_logger(__name__)


class DatabaseError(Exception):
    """Custom exception for database errors"""
    pass


class DatabaseService:
    """
    Professional database service with connection management and error handling.
    """

    def __init__(self):
        """Initialize database service"""
        self._inventory_conn_string = Config.get_inventory_connection_string()
        self._assistant_conn_string = Config.get_assistant_connection_string()
        logger.info("DatabaseService initialized")

    # ========================================
    # Connection Management
    # ========================================

    @contextmanager
    def get_inventory_connection(self):
        """
        Context manager for Inventory database connections.

        Usage:
            with db_service.get_inventory_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM table")
        """
        conn = None
        try:
            logger.debug("Establishing Inventory database connection")
            conn = pyodbc.connect(
                self._inventory_conn_string,
                timeout=Config.QUERY_TIMEOUT_SECONDS
            )
            conn.timeout = Config.QUERY_TIMEOUT_SECONDS
            yield conn

        except pyodbc.Error as e:
            logger.error(f"Inventory database connection error: {str(e)}", exc_info=True)
            raise DatabaseError(f"Failed to connect to Inventory database: {str(e)}")

        except Exception as e:
            logger.error(f"Unexpected error in Inventory connection: {str(e)}", exc_info=True)
            raise DatabaseError(f"Database connection error: {str(e)}")

        finally:
            if conn:
                try:
                    conn.close()
                    logger.debug("Inventory database connection closed")
                except Exception as e:
                    logger.warning(f"Error closing Inventory connection: {str(e)}")

    @contextmanager
    def get_assistant_connection(self):
        """
        Context manager for Assistant database connections.

        Usage:
            with db_service.get_assistant_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM Users")
        """
        conn = None
        try:
            logger.debug("Establishing Assistant database connection")
            conn = pyodbc.connect(
                self._assistant_conn_string,
                timeout=Config.QUERY_TIMEOUT_SECONDS
            )
            conn.timeout = Config.QUERY_TIMEOUT_SECONDS
            yield conn

        except pyodbc.Error as e:
            logger.error(f"Assistant database connection error: {str(e)}", exc_info=True)
            raise DatabaseError(f"Failed to connect to Assistant database: {str(e)}")

        except Exception as e:
            logger.error(f"Unexpected error in Assistant connection: {str(e)}", exc_info=True)
            raise DatabaseError(f"Database connection error: {str(e)}")

        finally:
            if conn:
                try:
                    conn.close()
                    logger.debug("Assistant database connection closed")
                except Exception as e:
                    logger.warning(f"Error closing Assistant connection: {str(e)}")

    # ========================================
    # Query Execution Methods
    # ========================================

    def execute_query_inventory(
        self,
        query: str,
        params: Optional[Tuple] = None,
        fetch_all: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Execute a SELECT query on Inventory database and return results as list of dicts.

        Args:
            query: SQL SELECT query
            params: Query parameters for parameterized queries
            fetch_all: If True, fetch all rows; if False, fetch one row

        Returns:
            List of dictionaries with column names as keys

        Raises:
            DatabaseError: If query execution fails
        """
        try:
            logger.debug(f"Executing Inventory query: {query[:100]}...")

            with self.get_inventory_connection() as conn:
                cursor = conn.cursor()

                # Execute query with parameters
                if params:
                    cursor.execute(query, params)
                else:
                    cursor.execute(query)

                # Get column names
                columns = [column[0] for column in cursor.description]

                # Fetch results
                if fetch_all:
                    rows = cursor.fetchall()
                else:
                    row = cursor.fetchone()
                    rows = [row] if row else []

                # Convert to list of dictionaries
                results = []
                for row in rows:
                    row_dict = {}
                    for idx, value in enumerate(row):
                        row_dict[columns[idx]] = value
                    results.append(row_dict)

                logger.info(f"Inventory query returned {len(results)} rows")
                return results

        except pyodbc.Error as e:
            logger.error(f"Inventory query execution error: {str(e)}", exc_info=True)
            raise DatabaseError(f"Query execution failed: {str(e)}")

        except Exception as e:
            logger.error(f"Unexpected error in Inventory query: {str(e)}", exc_info=True)
            raise DatabaseError(f"Query error: {str(e)}")

    def execute_query_assistant(
        self,
        query: str,
        params: Optional[Tuple] = None,
        fetch_all: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Execute a SELECT query on Assistant database and return results as list of dicts.

        Args:
            query: SQL SELECT query
            params: Query parameters for parameterized queries
            fetch_all: If True, fetch all rows; if False, fetch one row

        Returns:
            List of dictionaries with column names as keys

        Raises:
            DatabaseError: If query execution fails
        """
        try:
            logger.debug(f"Executing Assistant query: {query[:100]}...")

            with self.get_assistant_connection() as conn:
                cursor = conn.cursor()

                # Execute query with parameters
                if params:
                    cursor.execute(query, params)
                else:
                    cursor.execute(query)

                # Get column names
                columns = [column[0] for column in cursor.description]

                # Fetch results
                if fetch_all:
                    rows = cursor.fetchall()
                else:
                    row = cursor.fetchone()
                    rows = [row] if row else []

                # Convert to list of dictionaries
                results = []
                for row in rows:
                    row_dict = {}
                    for idx, value in enumerate(row):
                        row_dict[columns[idx]] = value
                    results.append(row_dict)

                logger.info(f"Assistant query returned {len(results)} rows")
                return results

        except pyodbc.Error as e:
            logger.error(f"Assistant query execution error: {str(e)}", exc_info=True)
            raise DatabaseError(f"Query execution failed: {str(e)}")

        except Exception as e:
            logger.error(f"Unexpected error in Assistant query: {str(e)}", exc_info=True)
            raise DatabaseError(f"Query error: {str(e)}")

    def execute_non_query_assistant(
        self,
        query: str,
        params: Optional[Tuple] = None
    ) -> int:
        """
        Execute INSERT, UPDATE, or DELETE query on Assistant database.

        Args:
            query: SQL INSERT/UPDATE/DELETE query
            params: Query parameters for parameterized queries

        Returns:
            Number of rows affected

        Raises:
            DatabaseError: If query execution fails
        """
        try:
            logger.debug(f"Executing Assistant non-query: {query[:100]}...")

            with self.get_assistant_connection() as conn:
                cursor = conn.cursor()

                # Execute query with parameters
                if params:
                    cursor.execute(query, params)
                else:
                    cursor.execute(query)

                # Commit transaction
                conn.commit()

                rows_affected = cursor.rowcount
                logger.info(f"Assistant non-query affected {rows_affected} rows")

                return rows_affected

        except pyodbc.Error as e:
            logger.error(f"Assistant non-query execution error: {str(e)}", exc_info=True)
            raise DatabaseError(f"Query execution failed: {str(e)}")

        except Exception as e:
            logger.error(f"Unexpected error in Assistant non-query: {str(e)}", exc_info=True)
            raise DatabaseError(f"Query error: {str(e)}")

    def execute_scalar_assistant(
        self,
        query: str,
        params: Optional[Tuple] = None
    ) -> Any:
        """
        Execute query and return a single scalar value.

        Args:
            query: SQL query that returns a single value
            params: Query parameters

        Returns:
            Single scalar value

        Raises:
            DatabaseError: If query execution fails
        """
        try:
            logger.debug(f"Executing Assistant scalar query: {query[:100]}...")

            with self.get_assistant_connection() as conn:
                cursor = conn.cursor()

                if params:
                    cursor.execute(query, params)
                else:
                    cursor.execute(query)

                result = cursor.fetchone()
                value = result[0] if result else None

                logger.debug(f"Scalar query returned: {value}")
                return value

        except pyodbc.Error as e:
            logger.error(f"Assistant scalar query error: {str(e)}", exc_info=True)
            raise DatabaseError(f"Query execution failed: {str(e)}")

        except Exception as e:
            logger.error(f"Unexpected error in Assistant scalar query: {str(e)}", exc_info=True)
            raise DatabaseError(f"Query error: {str(e)}")

    # ========================================
    # Health Check
    # ========================================

    def test_connections(self) -> Dict[str, bool]:
        """
        Test connectivity to both databases.

        Returns:
            Dictionary with connection status for each database
        """
        results = {
            'inventory': False,
            'assistant': False
        }

        # Test Inventory database
        try:
            with self.get_inventory_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT 1")
                cursor.fetchone()
                results['inventory'] = True
                logger.info("✓ Inventory database connection successful")
        except Exception as e:
            logger.error(f"✗ Inventory database connection failed: {str(e)}")

        # Test Assistant database
        try:
            with self.get_assistant_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT 1")
                cursor.fetchone()
                results['assistant'] = True
                logger.info("✓ Assistant database connection successful")
        except Exception as e:
            logger.error(f"✗ Assistant database connection failed: {str(e)}")

        return results


# Create singleton instance
db_service = DatabaseService()
