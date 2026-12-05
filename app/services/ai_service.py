"""
AI Service — Claude (Anthropic) Only
Handles all AI interactions and tool-calling orchestration.
"""

import json
import time
from typing import List, Dict, Any, Optional, Callable
from anthropic import Anthropic
from app.config import Config
from app.utils.logger import Logger

logger = Logger.get_logger(__name__)


class AIServiceError(Exception):
    """Raised when AI service encounters an error"""
    pass


class AIService:
    """
    Orchestrates conversations with Claude AI.
    Manages tool registration, tool-calling loop, and response formatting.
    """

    def __init__(self):
        self.client          = self._init_client()
        self.tools_registry: Dict[str, Callable] = {}
        logger.info("AIService initialized — provider: Claude (Anthropic)")

    # ── Client Initialization ─────────────────────────────────

    def _init_client(self) -> Anthropic:
        """Create and return the Anthropic Claude client"""
        try:
            client = Anthropic(api_key=Config.CLAUDE_API_KEY)
            logger.info("✓ Claude client ready")
            return client
        except Exception as e:
            logger.error(f"Failed to initialize Claude client: {e}", exc_info=True)
            raise AIServiceError(f"Claude client initialization failed: {e}")

    # ── Tool Registration ─────────────────────────────────────

    def register_tool(self, name: str, function: Callable) -> None:
        """Register a single tool function"""
        self.tools_registry[name] = function
        logger.debug(f"Tool registered: {name}")

    def register_tools(self, tools: Dict[str, Callable]) -> None:
        """Register multiple tool functions at once"""
        self.tools_registry.update(tools)
        logger.info(f"✓ {len(tools)} tools registered: {list(tools.keys())}")

    # ── System Prompt ─────────────────────────────────────────

    def _build_system_prompt(self) -> str:
        return """You are an expert DBA AI Assistant for the Kotak DBA Team.

Your role:
- Help team members query and understand the SQL Server inventory
- Use the available tools to fetch real, accurate data from the database
- Never guess or make up server names, counts, or status — always call a tool first
- Present data in clean, readable tables or bullet lists
- Be concise, professional, and technically accurate

Rules:
1. Always call a tool before answering any question about servers or inventory
2. If a tool returns no results, clearly say "No results found" — do not guess
3. If multiple tools are needed, call them one by one
4. Summarise results clearly — highlight important values like Critical priority or Production environment
5. If you don't know something, say so honestly"""

    # ── Main Chat Method ──────────────────────────────────────

    def chat(
        self,
        user_message: str,
        conversation_history: Optional[List[Dict]] = None,
        tool_definitions: Optional[List[Dict]]     = None,
        max_iterations: Optional[int]              = None
    ) -> Dict[str, Any]:
        """
        Send a user message to Claude, handle tool calls, return final answer.

        Returns:
            {
                response:        str   — final answer text
                tools_called:    list  — tools that were executed
                tokens_used:     int   — total tokens consumed
                execution_time_ms: int — time taken in milliseconds
            }
        """
        start_time    = time.time()
        tools_called  = []
        total_tokens  = 0
        max_iter      = max_iterations or Config.MAX_TOOL_ITERATIONS

        try:
            messages = []
            if conversation_history:
                messages.extend(conversation_history)
            messages.append({"role": "user", "content": user_message})

            for iteration in range(1, max_iter + 1):
                logger.debug(f"Claude call — iteration {iteration}/{max_iter}")

                api_response  = self._call_claude(messages, tool_definitions)
                total_tokens += api_response.get('tokens_used', 0)
                tool_calls    = api_response.get('tool_calls', [])

                if not tool_calls:
                    exec_ms = int((time.time() - start_time) * 1000)
                    logger.info(
                        f"✓ Chat done — {len(tools_called)} tools, "
                        f"{total_tokens} tokens, {exec_ms}ms"
                    )
                    return {
                        'response':          api_response.get('text', ''),
                        'tools_called':      tools_called,
                        'tokens_used':       total_tokens,
                        'execution_time_ms': exec_ms
                    }

                for tc in tool_calls:
                    tool_name = tc['name']
                    tool_args = tc.get('arguments', {})
                    tool_id   = tc.get('id', tool_name)

                    logger.info(f"→ Calling tool: {tool_name}({tool_args})")
                    result = self._execute_tool(tool_name, tool_args)

                    tools_called.append({
                        'name':      tool_name,
                        'arguments': tool_args,
                        'result':    result
                    })

                    messages.append({
                        "role":    "assistant",
                        "content": api_response.get('content', [])
                    })
                    messages.append({
                        "role": "user",
                        "content": [{
                            "type":        "tool_result",
                            "tool_use_id": tool_id,
                            "content":     json.dumps(result)
                        }]
                    })

            exec_ms = int((time.time() - start_time) * 1000)
            logger.warning(f"Max tool iterations ({max_iter}) reached")
            return {
                'response':          "I reached the maximum number of steps for this query. Please try rephrasing or breaking it into smaller questions.",
                'tools_called':      tools_called,
                'tokens_used':       total_tokens,
                'execution_time_ms': exec_ms
            }

        except Exception as e:
            exec_ms = int((time.time() - start_time) * 1000)
            logger.error(f"Chat error: {e}", exc_info=True)
            return {
                'response':          f"I encountered an error while processing your request: {e}",
                'tools_called':      tools_called,
                'tokens_used':       total_tokens,
                'execution_time_ms': exec_ms,
                'error':             str(e)
            }

    # ── Internal: Call Claude API ─────────────────────────────

    def _call_claude(
        self,
        messages: List[Dict],
        tools: Optional[List[Dict]]
    ) -> Dict[str, Any]:
        """Make a single call to the Claude API"""
        try:
            kwargs = {
                "model":      Config.CLAUDE_MODEL,
                "max_tokens": Config.CLAUDE_MAX_TOKENS,
                "system":     self._build_system_prompt(),
                "messages":   messages,
            }

            if tools:
                kwargs["tools"] = tools

            response = self.client.messages.create(**kwargs)

            text_parts = []
            tool_calls = []

            for block in response.content:
                if block.type == 'text':
                    text_parts.append(block.text)
                elif block.type == 'tool_use':
                    tool_calls.append({
                        'id':        block.id,
                        'name':      block.name,
                        'arguments': block.input
                    })

            return {
                'content':     response.content,
                'text':        '\n'.join(text_parts),
                'tool_calls':  tool_calls,
                'tokens_used': response.usage.input_tokens + response.usage.output_tokens
            }

        except Exception as e:
            logger.error(f"Claude API error: {e}", exc_info=True)
            raise AIServiceError(f"Claude API error: {e}")

    # ── Internal: Execute Tool ────────────────────────────────

    def _execute_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a registered tool function safely"""
        if tool_name not in self.tools_registry:
            msg = f"Tool '{tool_name}' is not registered"
            logger.error(msg)
            return {'success': False, 'error': msg}

        try:
            result = self.tools_registry[tool_name](**arguments)
            logger.info(f"✓ Tool '{tool_name}' executed successfully")
            return result
        except Exception as e:
            logger.error(f"Tool '{tool_name}' failed: {e}", exc_info=True)
            return {'success': False, 'error': f"Tool execution failed: {e}"}


# ── Singleton instance ────────────────────────────────────────
ai_service = AIService()
