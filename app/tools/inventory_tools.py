"""
Inventory Tools
Provides AI-callable functions to query MSSQL Inventory database.
These tools are exposed to the AI and can be called based on user questions.
"""

from typing import List, Dict, Any, Optional
from app.config import Config
from app.services.database_service import db_service, DatabaseError
from app.utils.logger import Logger
from app.utils.validators import Validators

logger = Logger.get_logger(__name__)


class InventoryTools:
    """
    Collection of tools that AI can call to query the MSSQL Inventory.
    Each method is designed to be safe, read-only, and returns structured data.
    """

    @staticmethod
    def list_mssql_servers(
        environment: Optional[str] = None,
        priority: Optional[str] = None,
        status: Optional[str] = None,
        is_clustered: Optional[str] = None,
        is_alwayson: Optional[str] = None,
        location: Optional[str] = None,
        limit: int = 100
    ) -> Dict[str, Any]:
        """
        Retrieve list of MSSQL servers from inventory with optional filters.

        Args:
            environment: Filter by environment (e.g., 'Production', 'UAT', 'Development')
            priority: Filter by priority level (e.g., 'Critical', 'High', 'Medium', 'Low')
            status: Filter by status (e.g., 'Active', 'Inactive')
            is_clustered: Filter by cluster status ('Yes', 'No')
            is_alwayson: Filter by AlwaysOn availability ('Yes', 'No')
            location: Filter by location/datacenter
            limit: Maximum number of results (default: 100, max: 1000)

        Returns:
            Dictionary containing:
                - success: Boolean
                - count: Number of servers found
                - servers: List of server dictionaries
                - message: Descriptive message
        """
        try:
            logger.info(f"Listing MSSQL servers with filters: env={environment}, priority={priority}")

            # Validate and cap limit
            limit = min(limit, Config.MAX_RESULTS_PER_QUERY)

            # Build dynamic WHERE clause
            where_conditions = []
            params = []

            if environment:
                where_conditions.append("Environment = ?")
                params.append(environment)

            if priority:
                where_conditions.append("Priority = ?")
                params.append(priority)

            if status:
                where_conditions.append("Status = ?")
                params.append(status)

            if is_clustered:
                where_conditions.append("Is_Clustered = ?")
                params.append(is_clustered)

            if is_alwayson:
                where_conditions.append("Is_AlwaysON = ?")
                params.append(is_alwayson)

            if location:
                where_conditions.append("Location LIKE ?")
                params.append(f"%{location}%")

            # Build WHERE clause
            where_clause = " AND ".join(where_conditions) if where_conditions else "1=1"

            # Execute query
            query = f"""
                SELECT TOP (?)
                    Server_Name, Instance_Name, Instance_Type, Environment, Priority,
                    Status, Location, DBMS, Is_Clustered, Is_AlwaysON, Listener,
                    Version, Edition, CPU, Memory_GB, OS_Version,
                    BU, ApplicationName, Criticality, ServerType, Updated_Date
                FROM MSSQL_InstanceDetails
                WHERE {where_clause}
                ORDER BY Environment, Priority DESC, Server_Name
            """

            # Add limit as first parameter
            params.insert(0, limit)

            results = db_service.execute_query_inventory(query, params=tuple(params))

            # Format response
            response = {
                'success': True,
                'count': len(results),
                'servers': results,
                'message': f"Found {len(results)} server(s) matching the criteria"
            }

            if len(results) == limit:
                response['message'] += f" (limited to {limit} results)"

            logger.info(f"✓ Retrieved {len(results)} servers")
            return response

        except DatabaseError as e:
            logger.error(f"Database error in list_mssql_servers: {str(e)}")
            return {
                'success': False,
                'count': 0,
                'servers': [],
                'message': f"Database error: {str(e)}"
            }

        except Exception as e:
            logger.error(f"Unexpected error in list_mssql_servers: {str(e)}", exc_info=True)
            return {
                'success': False,
                'count': 0,
                'servers': [],
                'message': f"Error retrieving servers: {str(e)}"
            }

    @staticmethod
    def search_servers_by_name(search_term: str, limit: int = 50) -> Dict[str, Any]:
        """
        Search for MSSQL servers by name pattern.

        Args:
            search_term: Search term for server name (supports wildcards)
            limit: Maximum number of results

        Returns:
            Dictionary with search results
        """
        try:
            logger.info(f"Searching servers by name: {search_term}")

            if not search_term or len(search_term) < 2:
                return {
                    'success': False,
                    'count': 0,
                    'servers': [],
                    'message': 'Search term must be at least 2 characters'
                }

            # Sanitize search term
            search_term = Validators.sanitize_sql_input(search_term)

            # Cap limit
            limit = min(limit, Config.MAX_RESULTS_PER_QUERY)

            query = """
                SELECT TOP (?)
                    Server_Name, Instance_Name, Environment, Priority, Status,
                    Is_Clustered, Is_AlwaysON, Location, Version, Edition,
                    CPU, Memory_GB, ApplicationName, Criticality
                FROM MSSQL_InstanceDetails
                WHERE Server_Name LIKE ? OR Instance_Name LIKE ?
                ORDER BY Environment, Server_Name
            """

            search_pattern = f"%{search_term}%"
            results = db_service.execute_query_inventory(
                query,
                params=(limit, search_pattern, search_pattern)
            )

            return {
                'success': True,
                'count': len(results),
                'servers': results,
                'message': f"Found {len(results)} server(s) matching '{search_term}'"
            }

        except Exception as e:
            logger.error(f"Error in search_servers_by_name: {str(e)}", exc_info=True)
            return {
                'success': False,
                'count': 0,
                'servers': [],
                'message': f"Search error: {str(e)}"
            }

    @staticmethod
    def get_server_details(server_name: str) -> Dict[str, Any]:
        """
        Get detailed information about a specific server.

        Args:
            server_name: Name of the server

        Returns:
            Dictionary with server details
        """
        try:
            logger.info(f"Getting details for server: {server_name}")

            query = """
                SELECT *
                FROM MSSQL_InstanceDetails
                WHERE Server_Name = ?
            """

            results = db_service.execute_query_inventory(
                query,
                params=(server_name,),
                fetch_all=False
            )

            if results:
                return {
                    'success': True,
                    'server': results[0],
                    'message': f"Retrieved details for {server_name}"
                }
            else:
                return {
                    'success': False,
                    'server': None,
                    'message': f"Server '{server_name}' not found in inventory"
                }

        except Exception as e:
            logger.error(f"Error in get_server_details: {str(e)}", exc_info=True)
            return {
                'success': False,
                'server': None,
                'message': f"Error retrieving server details: {str(e)}"
            }

    @staticmethod
    def get_inventory_summary() -> Dict[str, Any]:
        """
        Get summary statistics of the MSSQL inventory.

        Returns:
            Dictionary with inventory statistics
        """
        try:
            logger.info("Getting inventory summary")

            query = """
                SELECT
                    COUNT(*) as TotalServers,
                    SUM(CASE WHEN Environment = 'Production' THEN 1 ELSE 0 END) as ProductionServers,
                    SUM(CASE WHEN Environment = 'UAT' THEN 1 ELSE 0 END) as UATServers,
                    SUM(CASE WHEN Environment = 'Development' THEN 1 ELSE 0 END) as DevelopmentServers,
                    SUM(CASE WHEN Status = 'Active' THEN 1 ELSE 0 END) as ActiveServers,
                    SUM(CASE WHEN Status = 'Inactive' THEN 1 ELSE 0 END) as InactiveServers,
                    SUM(CASE WHEN Is_Clustered = 'Yes' THEN 1 ELSE 0 END) as ClusteredServers,
                    SUM(CASE WHEN Is_AlwaysON = 'Yes' THEN 1 ELSE 0 END) as AlwaysOnServers,
                    SUM(CASE WHEN Priority = 'Critical' THEN 1 ELSE 0 END) as CriticalServers,
                    SUM(CASE WHEN Criticality = 'High' THEN 1 ELSE 0 END) as HighCriticalityServers
                FROM MSSQL_InstanceDetails
            """

            results = db_service.execute_query_inventory(query, fetch_all=False)

            if results:
                summary = results[0]
                return {
                    'success': True,
                    'summary': summary,
                    'message': f"Inventory contains {summary.get('TotalServers', 0)} total servers"
                }
            else:
                return {
                    'success': False,
                    'summary': {},
                    'message': 'Failed to retrieve inventory summary'
                }

        except Exception as e:
            logger.error(f"Error in get_inventory_summary: {str(e)}", exc_info=True)
            return {
                'success': False,
                'summary': {},
                'message': f"Error retrieving summary: {str(e)}"
            }

    @staticmethod
    def get_servers_by_environment(environment: str) -> Dict[str, Any]:
        """
        Get all servers for a specific environment.

        Args:
            environment: Environment name (e.g., 'Production', 'UAT', 'Development')

        Returns:
            Dictionary with filtered servers
        """
        return InventoryTools.list_mssql_servers(environment=environment)

    @staticmethod
    def get_critical_servers() -> Dict[str, Any]:
        """
        Get all critical/high priority servers.

        Returns:
            Dictionary with critical servers
        """
        return InventoryTools.list_mssql_servers(priority='Critical')


# Tool definitions for AI
# This dictionary describes all available tools in a format AI can understand
INVENTORY_TOOL_DEFINITIONS = [
    {
        "name": "list_mssql_servers",
        "description": "Retrieve list of MSSQL servers from inventory. Use this to get servers based on environment, priority, status, clustering, or location. Can filter and return up to 1000 servers.",
        "parameters": {
            "type": "object",
            "properties": {
                "environment": {
                    "type": "string",
                    "description": "Filter by environment: 'Production', 'UAT', 'Development', etc.",
                    "enum": ["Production", "UAT", "Development"]
                },
                "priority": {
                    "type": "string",
                    "description": "Filter by priority level: 'Critical', 'High', 'Medium', 'Low'",
                    "enum": ["Critical", "High", "Medium", "Low"]
                },
                "status": {
                    "type": "string",
                    "description": "Filter by status: 'Active' or 'Inactive'",
                    "enum": ["Active", "Inactive"]
                },
                "is_clustered": {
                    "type": "string",
                    "description": "Filter by cluster status: 'Yes' or 'No'",
                    "enum": ["Yes", "No"]
                },
                "is_alwayson": {
                    "type": "string",
                    "description": "Filter by AlwaysOn availability: 'Yes' or 'No'",
                    "enum": ["Yes", "No"]
                },
                "location": {
                    "type": "string",
                    "description": "Filter by location/datacenter name (partial match supported)"
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of results to return (default: 100, max: 1000)",
                    "minimum": 1,
                    "maximum": 1000
                }
            }
        }
    },
    {
        "name": "search_servers_by_name",
        "description": "Search for MSSQL servers by name pattern. Use this when user asks about a specific server or wants to find servers with names containing specific text.",
        "parameters": {
            "type": "object",
            "properties": {
                "search_term": {
                    "type": "string",
                    "description": "Server name or partial name to search for (minimum 2 characters)"
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of results (default: 50)",
                    "minimum": 1,
                    "maximum": 500
                }
            },
            "required": ["search_term"]
        }
    },
    {
        "name": "get_server_details",
        "description": "Get detailed information about a specific server. Use this when user asks for complete details about one particular server.",
        "parameters": {
            "type": "object",
            "properties": {
                "server_name": {
                    "type": "string",
                    "description": "Exact name of the server"
                }
            },
            "required": ["server_name"]
        }
    },
    {
        "name": "get_inventory_summary",
        "description": "Get summary statistics of the entire MSSQL inventory. Use this when user asks about overall statistics, counts, or inventory overview.",
        "parameters": {
            "type": "object",
            "properties": {}
        }
    },
    {
        "name": "get_servers_by_environment",
        "description": "Get all servers for a specific environment. Shortcut for filtering by environment.",
        "parameters": {
            "type": "object",
            "properties": {
                "environment": {
                    "type": "string",
                    "description": "Environment name: 'Production', 'UAT', or 'Development'",
                    "enum": ["Production", "UAT", "Development"]
                }
            },
            "required": ["environment"]
        }
    },
    {
        "name": "get_critical_servers",
        "description": "Get all critical/high priority servers. Use this when user asks about critical or important servers.",
        "parameters": {
            "type": "object",
            "properties": {}
        }
    }
]
