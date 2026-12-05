"""
AI Service
Orchestrates AI interactions, tool calling, and response generation.
Supports multiple AI providers: Claude, OpenAI, Azure OpenAI.
"""

import json
import time
from typing import List, Dict, Any, Optional, Callable
from app.config import Config
from app.utils.logger import Logger

logger = Logger.get_logger(__name__)

# Import AI SDKs based on configuration
if Config.AI_PROVIDER == 'claude':
    from anthropic import Anthropic
elif Config.AI_PROVIDER == 'openai':
    from openai import OpenAI
elif Config.AI_PROVIDER == 'azure_openai':
    from openai import AzureOpenAI


class AIServiceError(Exception):
    """Custom exception for AI service errors"""
    pass


class AIService:
    """
    Professional AI service with tool calling capabilities.
    Supports Claude (Anthropic), OpenAI, and Azure OpenAI.
    """

    def __init__(self):
        """Initialize AI service based on configuration"""
        self.provider = Config.AI_PROVIDER
        self.client = self._initialize_client()
        self.tools_registry: Dict[str, Callable] = {}
        logger.info(f"AIService initialized with provider: {self.provider}")

    def _initialize_client(self):
        """Initialize the appropriate AI client based on provider"""
        try:
            if self.provider == 'claude':
                client = Anthropic(api_key=Config.CLAUDE_API_KEY)
                logger.info("✓ Claude (Anthropic) client initialized")
                return client

            elif self.provider == 'openai':
                client = OpenAI(api_key=Config.OPENAI_API_KEY)
                logger.info("✓ OpenAI client initialized")
                return client

            elif self.provider == 'azure_openai':
                client = AzureOpenAI(
                    api_key=Config.AZURE_OPENAI_API_KEY,
                    api_version=Config.AZURE_OPENAI_API_VERSION,
                    azure_endpoint=Config.AZURE_OPENAI_ENDPOINT
                )
                logger.info("✓ Azure OpenAI client initialized")
                return client

            else:
                raise AIServiceError(f"Unsupported AI provider: {self.provider}")

        except Exception as e:
            logger.error(f"Failed to initialize AI client: {str(e)}", exc_info=True)
            raise AIServiceError(f"AI client initialization failed: {str(e)}")

    def register_tool(self, name: str, function: Callable) -> None:
        """
        Register a tool function that AI can call.

        Args:
            name: Name of the tool (must match tool definition)
            function: Python function to execute
        """
        self.tools_registry[name] = function
        logger.debug(f"Tool registered: {name}")

    def register_tools(self, tools: Dict[str, Callable]) -> None:
        """
        Register multiple tools at once.

        Args:
            tools: Dictionary of {tool_name: function}
        """
        self.tools_registry.update(tools)
        logger.info(f"✓ Registered {len(tools)} tools: {list(tools.keys())}")

    def _build_system_prompt(self) -> str:
        """Build the system prompt for AI"""
        return """You are an expert DBA (Database Administrator) AI Assistant.

Your role:
- Help users query and analyze their MSSQL Server inventory
- Answer questions about server health, configuration, and status
- Use available tools to retrieve accurate, real-time data from the database
- Provide clear, concise, and professional responses

Guidelines:
1. ALWAYS use tools to fetch data - never make up or assume information
2. If a user asks about issues, health, or status, explain that you currently only have inventory data
3. Present data in clear, well-formatted tables or lists
4. When multiple servers match, summarize key information
5. If no data found, clearly state that and suggest alternatives
6. Be professional and technical when needed, but friendly and helpful

Available data:
- MSSQL Server inventory (servers, instances, environments, configurations)
- Server metadata (CPU, memory, OS, versions, clustering, AlwaysOn)

You can call multiple tools if needed to answer the user's question completely."""

    def _convert_tools_for_provider(self, tool_definitions: List[Dict]) -> List[Dict]:
        """
        Convert tool definitions to provider-specific format.

        Args:
            tool_definitions: List of tool definitions

        Returns:
            Converted tool definitions for the specific provider
        """
        if self.provider == 'claude':
            # Claude uses tools format directly
            return tool_definitions

        elif self.provider in ['openai', 'azure_openai']:
            # OpenAI uses functions format
            converted = []
            for tool in tool_definitions:
                converted.append({
                    "type": "function",
                    "function": {
                        "name": tool["name"],
                        "description": tool["description"],
                        "parameters": tool["parameters"]
                    }
                })
            return converted

        return tool_definitions

    def chat(
        self,
        user_message: str,
        conversation_history: Optional[List[Dict[str, str]]] = None,
        tool_definitions: Optional[List[Dict]] = None,
        max_iterations: int = None
    ) -> Dict[str, Any]:
        """
        Send a chat message and handle tool calling loop.

        Args:
            user_message: User's question/message
            conversation_history: Previous messages in the conversation
            tool_definitions: List of available tool definitions
            max_iterations: Maximum tool calling iterations (default from config)

        Returns:
            Dictionary containing:
                - response: Final AI response text
                - tools_called: List of tools that were executed
                - tokens_used: Total tokens consumed
                - execution_time_ms: Execution time in milliseconds
        """
        start_time = time.time()
        tools_called = []
        total_tokens = 0
        max_iter = max_iterations or Config.MAX_TOOL_ITERATIONS

        try:
            logger.info(f"Processing chat request with {self.provider}")

            # Build messages
            messages = []

            # Add conversation history if provided
            if conversation_history:
                messages.extend(conversation_history)

            # Add current user message
            messages.append({
                "role": "user",
                "content": user_message
            })

            # Convert tools for provider
            tools = self._convert_tools_for_provider(tool_definitions) if tool_definitions else None

            # Tool calling loop
            iteration = 0
            while iteration < max_iter:
                iteration += 1
                logger.debug(f"Tool calling iteration {iteration}/{max_iter}")

                # Call AI based on provider
                if self.provider == 'claude':
                    response = self._call_claude(messages, tools)
                elif self.provider in ['openai', 'azure_openai']:
                    response = self._call_openai(messages, tools)
                else:
                    raise AIServiceError(f"Unsupported provider: {self.provider}")

                # Track tokens
                total_tokens += response.get('tokens_used', 0)

                # Check if AI wants to call tools
                tool_calls = response.get('tool_calls', [])

                if not tool_calls:
                    # No more tools to call, return final response
                    execution_time_ms = int((time.time() - start_time) * 1000)

                    logger.info(
                        f"✓ Chat completed: {len(tools_called)} tools called, "
                        f"{total_tokens} tokens, {execution_time_ms}ms"
                    )

                    return {
                        'response': response.get('content', ''),
                        'tools_called': tools_called,
                        'tokens_used': total_tokens,
                        'execution_time_ms': execution_time_ms
                    }

                # Execute tools
                for tool_call in tool_calls:
                    tool_name = tool_call['name']
                    tool_args = tool_call.get('arguments', {})
                    tool_id = tool_call.get('id', tool_name)

                    logger.info(f"→ Executing tool: {tool_name} with args: {tool_args}")

                    # Execute tool
                    tool_result = self._execute_tool(tool_name, tool_args)

                    # Track tool execution
                    tools_called.append({
                        'name': tool_name,
                        'arguments': tool_args,
                        'result': tool_result
                    })

                    # Add tool result to messages for next iteration
                    if self.provider == 'claude':
                        messages.append({
                            "role": "assistant",
                            "content": response.get('content', [])
                        })
                        messages.append({
                            "role": "user",
                            "content": [{
                                "type": "tool_result",
                                "tool_use_id": tool_id,
                                "content": json.dumps(tool_result)
                            }]
                        })
                    else:  # OpenAI
                        messages.append({
                            "role": "assistant",
                            "content": None,
                            "tool_calls": tool_calls
                        })
                        messages.append({
                            "role": "tool",
                            "tool_call_id": tool_id,
                            "name": tool_name,
                            "content": json.dumps(tool_result)
                        })

            # Max iterations reached
            execution_time_ms = int((time.time() - start_time) * 1000)
            logger.warning(f"Max tool iterations ({max_iter}) reached")

            return {
                'response': "I apologize, but I reached the maximum number of tool calls while processing your request. Please try rephrasing your question or breaking it into smaller parts.",
                'tools_called': tools_called,
                'tokens_used': total_tokens,
                'execution_time_ms': execution_time_ms
            }

        except Exception as e:
            logger.error(f"Chat processing error: {str(e)}", exc_info=True)
            execution_time_ms = int((time.time() - start_time) * 1000)

            return {
                'response': f"I encountered an error while processing your request: {str(e)}",
                'tools_called': tools_called,
                'tokens_used': total_tokens,
                'execution_time_ms': execution_time_ms,
                'error': str(e)
            }

    def _call_claude(self, messages: List[Dict], tools: Optional[List[Dict]]) -> Dict[str, Any]:
        """Call Claude API"""
        try:
            kwargs = {
                "model": Config.CLAUDE_MODEL,
                "max_tokens": Config.CLAUDE_MAX_TOKENS,
                "system": self._build_system_prompt(),
                "messages": messages
            }

            if tools:
                kwargs["tools"] = tools

            response = self.client.messages.create(**kwargs)

            # Parse response
            content = response.content
            tool_calls = []

            # Extract text and tool calls
            text_content = []
            for block in content:
                if block.type == 'text':
                    text_content.append(block.text)
                elif block.type == 'tool_use':
                    tool_calls.append({
                        'id': block.id,
                        'name': block.name,
                        'arguments': block.input
                    })

            return {
                'content': content,
                'text': '\n'.join(text_content),
                'tool_calls': tool_calls,
                'tokens_used': response.usage.input_tokens + response.usage.output_tokens
            }

        except Exception as e:
            logger.error(f"Claude API error: {str(e)}", exc_info=True)
            raise AIServiceError(f"Claude API error: {str(e)}")

    def _call_openai(self, messages: List[Dict], tools: Optional[List[Dict]]) -> Dict[str, Any]:
        """Call OpenAI API"""
        try:
            kwargs = {
                "model": Config.OPENAI_MODEL if self.provider == 'openai' else Config.AZURE_OPENAI_DEPLOYMENT,
                "messages": [{"role": "system", "content": self._build_system_prompt()}] + messages,
                "max_tokens": Config.OPENAI_MAX_TOKENS
            }

            if tools:
                kwargs["tools"] = tools
                kwargs["tool_choice"] = "auto"

            response = self.client.chat.completions.create(**kwargs)

            # Parse response
            message = response.choices[0].message
            tool_calls = []

            if message.tool_calls:
                for tc in message.tool_calls:
                    tool_calls.append({
                        'id': tc.id,
                        'name': tc.function.name,
                        'arguments': json.loads(tc.function.arguments)
                    })

            return {
                'content': message.content or '',
                'text': message.content or '',
                'tool_calls': tool_calls,
                'tokens_used': response.usage.total_tokens
            }

        except Exception as e:
            logger.error(f"OpenAI API error: {str(e)}", exc_info=True)
            raise AIServiceError(f"OpenAI API error: {str(e)}")

    def _execute_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute a registered tool function.

        Args:
            tool_name: Name of the tool
            arguments: Tool arguments

        Returns:
            Tool execution result
        """
        try:
            if tool_name not in self.tools_registry:
                error_msg = f"Tool '{tool_name}' not found in registry"
                logger.error(error_msg)
                return {
                    'success': False,
                    'error': error_msg
                }

            # Get tool function
            tool_function = self.tools_registry[tool_name]

            # Execute tool
            result = tool_function(**arguments)

            logger.info(f"✓ Tool '{tool_name}' executed successfully")
            return result

        except Exception as e:
            logger.error(f"Tool execution error ({tool_name}): {str(e)}", exc_info=True)
            return {
                'success': False,
                'error': f"Tool execution failed: {str(e)}"
            }


# Create singleton instance
ai_service = AIService()
