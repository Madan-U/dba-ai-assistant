# DBA AI Assistant — Standard Operating Procedure & Architecture Guide

**Version:** 1.0  
**Last Updated:** December 2026  
**Application:** DBA AI Assistant  
**Purpose:** Complete technical reference for understanding, operating, and maintaining the DBA AI Assistant system.

---

## Table of Contents

1. [System Overview](#1-system-overview)
2. [Architecture Diagram](#2-architecture-diagram)
3. [Technology Stack](#3-technology-stack)
4. [Component Breakdown](#4-component-breakdown)
5. [Request Flow — Step by Step](#5-request-flow--step-by-step)
6. [Tool Calling — How It Works](#6-tool-calling--how-it-works)
7. [File Structure & Responsibilities](#7-file-structure--responsibilities)
8. [Environment Configuration](#8-environment-configuration)
9. [Database Design](#9-database-design)
10. [Available Tools & Capabilities](#10-available-tools--capabilities)
11. [Sample Questions You Can Ask](#11-sample-questions-you-can-ask)
12. [How to Add a New Tool](#12-how-to-add-a-new-tool)
13. [Troubleshooting Guide](#13-troubleshooting-guide)
14. [Security Considerations](#14-security-considerations)

---

## 1. System Overview

The DBA AI Assistant is an internal web application that allows DBA team members to query the SQL Server inventory database using natural language. Instead of writing SQL queries manually, users can ask questions in plain English and the system will:

- Understand the intent of the question
- Automatically query the right database tables
- Return a formatted, human-readable answer

### What It Can Do
- List and filter SQL Server instances by environment, priority, status, location
- Search servers by name or IP
- Show server hardware details (CPU, Memory, OS)
- Display HA/DR configuration (AlwaysOn, Clustering)
- Provide inventory summary and statistics
- Show application ownership and business unit mapping

### What It Cannot Do
- Monitor real-time server health or performance
- Check backup status or job history
- Access servers directly or run commands
- Answer questions outside the inventory database scope

---

## 2. Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                        USER'S BROWSER                               │
│                                                                     │
│   ┌──────────────────────────────────────────────────────────────┐  │
│   │                     chat.html + chat.js                      │  │
│   │   User types question  ──►  HTTP POST /api/chat/message      │  │
│   │   AI response shown    ◄──  JSON response                    │  │
│   └──────────────────────────────────────────────────────────────┘  │
└───────────────────────────────┬─────────────────────────────────────┘
                                │  HTTP (port 5000)
                                ▼
┌─────────────────────────────────────────────────────────────────────┐
│                    FLASK APPLICATION SERVER                         │
│                     (Waitress WSGI — Windows)                       │
│                                                                     │
│   ┌─────────────────┐    ┌──────────────────────────────────────┐  │
│   │   auth.py       │    │             chat.py                  │  │
│   │  /api/auth/*    │    │        /api/chat/message             │  │
│   │  Login / JWT    │    │   1. Validate JWT token              │  │
│   └─────────────────┘    │   2. Save question to DB            │  │
│                          │   3. Call AI Service                 │  │
│                          │   4. Save response to DB            │  │
│                          │   5. Return JSON to browser         │  │
│                          └──────────────┬───────────────────────┘  │
└─────────────────────────────────────────┼───────────────────────────┘
                                          │
                                          ▼
┌─────────────────────────────────────────────────────────────────────┐
│                        AI SERVICE LAYER                             │
│                        (ai_service.py)                              │
│                                                                     │
│   Builds payload:                                                   │
│   ┌──────────────────────────────────────────────────────────────┐  │
│   │  System Prompt  +  User Message  +  Tool Definitions        │  │
│   └──────────────────────────────────────────────────────────────┘  │
│                                                                     │
│   Sends to ──────────────────────────────────────────────────────► │
└─────────────────────────────────────────────────────────────────────┘
                                          │
                                          ▼
┌─────────────────────────────────────────────────────────────────────┐
│               COMPANY LLM ENDPOINT (Internal)                       │
│           llm-interface.internal.company.com                        │
│                  (Claude via Anthropic API)                         │
│                                                                     │
│   Claude reads: question + tool descriptions                        │
│   Claude decides: which tool to call, with what parameters          │
│   Claude returns: tool_call instruction  OR  final text answer      │
└─────────────────────────────────────────────────────────────────────┘
                                          │
                          If tool_call ◄──┘
                                          │
                                          ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      TOOL EXECUTION LAYER                           │
│                     (inventory_tools.py)                            │
│                                                                     │
│   Python function is called with parameters from Claude             │
│   Function runs parameterised SQL query                             │
│   Result (rows) returned to AI Service                              │
│   AI Service feeds result back to Claude                            │
│   Loop repeats until Claude has enough data to answer               │
└─────────────────────────────────────────────────────────────────────┘
                                          │
                                          ▼
┌─────────────────────────────────────────────────────────────────────┐
│                        DATABASES (SQL Server)                       │
│                                                                     │
│   ┌──────────────────────────┐  ┌──────────────────────────────┐   │
│   │      DBA_Inventory       │  │       AI_AssistanceDB        │   │
│   │  MSSQL_InstanceDetails   │  │   Conversations, Users,      │   │
│   │  (read-only queries)     │  │   Audit Logs                 │   │
│   └──────────────────────────┘  └──────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 3. Technology Stack

| Layer | Technology | Purpose |
|---|---|---|
| Frontend | HTML, CSS, JavaScript | Chat UI |
| Backend | Python 3.x, Flask | Web application framework |
| WSGI Server | Waitress | Production server for Windows |
| AI Provider | Anthropic Claude | Language model |
| LLM Endpoint | Internal company endpoint | Routes API calls internally |
| Inventory DB | Microsoft SQL Server | SQL Server inventory data |
| Assistant DB | Microsoft SQL Server | Conversations, users, audit |
| DB Driver | ODBC Driver 17 for SQL Server | Python to SQL Server connection |
| Auth | JWT (JSON Web Token) | Session authentication |

---

## 4. Component Breakdown

### 4.1 Frontend — `static/js/chat.js`

Runs in the user's browser. Responsible for:
- Capturing the user's typed message
- Sending an authenticated HTTP POST request to the Flask API
- Displaying the AI response in the chat window
- Showing typing indicator while waiting for response
- Handling errors (network issues, server errors)

### 4.2 Flask Routes — `app/routes/`

| File | URL Prefix | Purpose |
|---|---|---|
| `auth.py` | `/api/auth` | Login, logout, token refresh |
| `chat.py` | `/api/chat` | Send message, get history, statistics |

### 4.3 AI Service — `app/services/ai_service.py`

The brain of the system. Handles:
- Initialising the Claude client with API key and company endpoint
- Building the message payload (system prompt + user message + tool definitions)
- Sending the request to the LLM
- Receiving Claude's response
- If Claude requests a tool — executing it and looping back
- Returning the final answer once Claude is done

### 4.4 Inventory Tools — `app/tools/inventory_tools.py`

Contains two things in one file:

**Part 1 — Python Functions (actual logic)**
Each function connects to `DBA_Inventory` and runs a SQL query. These are the functions Claude is allowed to call.

**Part 2 — Tool Definitions (descriptions for Claude)**
JSON descriptions at the bottom of the file that tell Claude what each tool does, when to use it, and what parameters it accepts.

### 4.5 Database Service — `app/services/database_service.py`

Low-level layer. Handles:
- Opening and closing SQL Server connections
- Executing queries safely using parameterised statements
- Returning results as Python dictionaries

### 4.6 Config — `app/config.py`

Reads all settings from the `.env` file. Every other module imports from here — no hardcoded values anywhere else.

---

## 5. Request Flow — Step by Step

The following describes what happens when a user asks:
> *"Show me all production SQL servers with AlwaysOn enabled"*

```
Step 1  USER TYPES
        ─────────
        User types question in browser chat box and presses Enter.
        chat.js captures the text.

Step 2  HTTP REQUEST
        ────────────
        chat.js sends:
        POST /api/chat/message
        Headers: { Authorization: Bearer <JWT token> }
        Body:    { "message": "Show me all production SQL servers with AlwaysOn enabled",
                   "session_id": "sess_abc123" }

Step 3  FLASK RECEIVES
        ───────────────
        chat.py receives the request.
        Validates the JWT token.
        Saves the question to AI_AssistanceDB with status = 'pending'.
        Calls ai_service.chat(user_message, tool_definitions)

Step 4  AI SERVICE BUILDS PAYLOAD
        ──────────────────────────
        ai_service.py prepares:
        {
          system:   "You are a DBA assistant. Always use tools...",
          messages: [{ role: "user", content: "Show me all production..." }],
          tools:    [ list_mssql_servers, search_servers_by_name, ... ]
        }
        Sends this to the company LLM endpoint.

Step 5  CLAUDE READS AND DECIDES
        ─────────────────────────
        Claude reads the question and the tool descriptions.
        It decides: "I need to call list_mssql_servers with
                     environment=Production and is_alwayson=Yes"
        Claude returns a tool_call instruction (NOT the final answer yet).

Step 6  PYTHON EXECUTES THE TOOL
        ─────────────────────────
        ai_service.py receives the tool_call.
        It calls: InventoryTools.list_mssql_servers(
                      environment="Production",
                      is_alwayson="Yes"
                  )
        inventory_tools.py runs this SQL:
        SELECT TOP 100
            Server_Name, Instance_Name, Environment, Is_AlwaysON, ...
        FROM MSSQL_InstanceDetails
        WHERE Environment = 'Production'
          AND Is_AlwaysON = 'Yes'
        Returns real rows from DBA_Inventory.

Step 7  RESULT SENT BACK TO CLAUDE
        ───────────────────────────
        ai_service.py adds the tool result to the conversation:
        {
          role: "user",
          content: [{ type: "tool_result", content: "[{Server_Name: SQL-PROD-01...}]" }]
        }
        Sends back to Claude.

Step 8  CLAUDE WRITES FINAL ANSWER
        ───────────────────────────
        Claude now has real data.
        It formats a clean, readable answer:
        "Here are the Production SQL Servers with AlwaysOn enabled:
         1. SQL-PROD-01 | Environment: Production | AlwaysOn: Yes | ..."

Step 9  FLASK SAVES AND RESPONDS
        ─────────────────────────
        chat.py saves the AI response to AI_AssistanceDB with status = 'completed'.
        Returns JSON to the browser:
        { success: true, response: "Here are the Production...", tools_called: [...] }

Step 10 BROWSER DISPLAYS
        ────────────────
        chat.js renders the AI response in the chat window.
        User sees the formatted answer.
```

---

## 6. Tool Calling — How It Works

### What is a Tool?

A tool is a Python function that Claude is allowed to call. Claude cannot access your database directly — it can only ask Python to run a function and return the result.

### How Claude Knows Which Tool to Pick

Each tool has a plain English description written in `inventory_tools.py`. Claude reads these descriptions and decides which tool matches the user's question.

**Example Tool Definition:**
```python
{
    "name": "list_mssql_servers",

    "description": "Retrieve list of MSSQL servers from inventory.
                    Use this to get servers based on environment,
                    priority, status, clustering, or location.",

    "parameters": {
        "environment": {
            "type": "string",
            "description": "Filter by environment: Production, UAT, Development"
        },
        "is_alwayson": {
            "type": "string",
            "description": "Filter by AlwaysOn: Yes or No"
        }
    }
}
```

Claude sees this description and understands: *"When the user asks about servers in a specific environment or with specific features, use this tool."*

### The Tool Loop

```
Claude ──► "Call list_mssql_servers(environment=Production)"
                        │
                        ▼
            Python runs SQL, gets rows
                        │
                        ▼
            Rows sent back to Claude
                        │
                        ▼
Claude ──► "I have enough data now. Here is the answer..."
                        │
                        ▼
                 Final answer returned
```

Claude can call up to **5 tools per question** (configured via `MAX_TOOL_ITERATIONS` in `.env`).

---

## 7. File Structure & Responsibilities

```
AI-Assistant/
│
├── run.py                          Entry point. Starts Waitress server.
├── .env                            All secrets and config (never commit this)
├── .env.example                    Template showing all required variables
├── requirements.txt                Python package dependencies
│
├── app/
│   ├── __init__.py                 Creates Flask app, registers routes
│   ├── config.py                   Reads .env, provides Config class
│   │
│   ├── routes/
│   │   ├── auth.py                 Login, logout, JWT token endpoints
│   │   └── chat.py                 /api/chat/message — main chat endpoint
│   │
│   ├── services/
│   │   ├── ai_service.py           Claude client, tool calling loop
│   │   └── database_service.py     SQL Server connection and query execution
│   │
│   ├── tools/
│   │   └── inventory_tools.py      Tool functions (SQL) + tool definitions (JSON)
│   │
│   ├── models/
│   │   └── conversation.py         Save/retrieve conversations from DB
│   │
│   └── utils/
│       ├── logger.py               Logging setup
│       ├── decorators.py           JWT auth decorator, error handling
│       └── validators.py           Input sanitisation
│
├── static/
│   ├── js/
│   │   ├── chat.js                 Chat page logic
│   │   └── auth.js                 Login page logic
│   └── css/                        Stylesheets
│
├── templates/
│   ├── index.html                  Login page
│   └── chat.html                   Chat interface
│
└── logs/
    └── app.log                     Application logs
```

---

## 8. Environment Configuration

All configuration is stored in the `.env` file in the project root. Never commit this file.

| Variable | Purpose | Example |
|---|---|---|
| `SECRET_KEY` | Flask session encryption key | 64-char hex string |
| `JWT_SECRET_KEY` | JWT token signing key | 64-char hex string |
| `INVENTORY_DB_SERVER` | SQL Server hostname for inventory | `sql-inv-01` |
| `INVENTORY_DB_NAME` | Inventory database name | `DBA_Inventory` |
| `INVENTORY_DB_USERNAME` | SQL Server login | `dba_app_user` |
| `INVENTORY_DB_PASSWORD` | SQL Server password | `*****` |
| `ASSISTANT_DB_SERVER` | SQL Server for conversations | `sql-inv-01` |
| `ASSISTANT_DB_NAME` | Conversations database | `AI_AssistanceDB` |
| `AI_PROVIDER` | LLM provider | `claude` |
| `CLAUDE_API_KEY` | Anthropic API key | `sk-ant-...` |
| `CLAUDE_MODEL` | Claude model version | `claude-sonnet-4-5-20250929` |
| `ANTHROPIC_BASE_URL` | Company internal LLM endpoint | `https://llm.internal.company.com` |
| `MAX_TOOL_ITERATIONS` | Max tool calls per question | `5` |
| `QUERY_TIMEOUT_SECONDS` | DB query timeout | `30` |

---

## 9. Database Design

### Database 1 — `DBA_Inventory`
**Purpose:** Read-only. Contains the SQL Server inventory.

**Key Table:** `MSSQL_InstanceDetails`

| Column | Description |
|---|---|
| `Server_Name` | Server hostname or IP |
| `Instance_Name` | SQL instance name |
| `Instance_Type` | Default / Named instance |
| `Environment` | Production / UAT / Development |
| `Priority` | Critical / High / Medium / Low |
| `Status` | Active / Inactive |
| `Location` | Datacenter or physical location |
| `Version` | SQL Server version |
| `Edition` | Enterprise / Standard etc. |
| `CPU` | Number of CPUs |
| `Memory_GB` | RAM in GB |
| `OS_Version` | Windows Server version |
| `Is_Clustered` | Yes / No |
| `Is_AlwaysON` | Yes / No |
| `Listener` | AlwaysOn listener name |
| `ApplicationName` | Application using this server |
| `BU` | Business unit owner |
| `Criticality` | High / Medium / Low |
| `Updated_Date` | Last updated timestamp |

---

### Database 2 — `AI_AssistanceDB`
**Purpose:** Read-Write. Stores users, conversations, and audit data.

**Key Tables:**

`Users` — application login accounts

`Conversations` — every question asked and answer given

| Column | Description |
|---|---|
| `ConversationID` | Unique ID |
| `UserID` | Who asked |
| `SessionID` | Conversation session |
| `UserQuestion` | The question typed |
| `AIResponse` | The answer returned |
| `ToolsCalled` | Which tools were used |
| `TokensUsed` | LLM tokens consumed |
| `ExecutionTimeMs` | How long it took |
| `Status` | pending / completed / failed |
| `CreatedAt` | Timestamp |

---

## 10. Available Tools & Capabilities

The following tools are currently registered and available to Claude:

| Tool Name | What It Does | Key Parameters |
|---|---|---|
| `list_mssql_servers` | Returns a filtered list of servers | environment, priority, status, is_clustered, is_alwayson, location |
| `search_servers_by_name` | Searches servers by name or IP (partial match) | search_term |
| `get_server_details` | Returns full details of one specific server | server_name (exact) |
| `get_inventory_summary` | Returns total counts — active/inactive, by environment, clustered etc. | none |
| `get_servers_by_environment` | Shortcut to list all servers in one environment | environment |
| `get_critical_servers` | Returns all Critical priority servers | none |

---

## 11. Sample Questions You Can Ask

### Inventory Overview
```
Give me an inventory summary
How many SQL servers do we have in total?
How many are active vs inactive?
How many clustered servers do we have?
```

### By Environment
```
Show all production SQL servers
List all UAT servers
Show development environment servers
```

### By Priority / Criticality
```
Show all critical priority servers
Which servers are high priority?
List medium and low priority servers
```

### By Configuration (HA/DR)
```
Show all AlwaysOn enabled servers
Which servers are clustered?
Show non-clustered production servers
Show production servers with both AlwaysOn and clustering
```

### By Status
```
List all inactive servers
Show active servers in production
Which servers are decommissioned?
```

### By Location
```
Show servers in datacenter Mumbai
List all servers in the DR location
```

### Search by Name or IP
```
Find servers with 'SQL01' in the name
Search for server named PROD-DB-01
Check server IP 10.6.2.100
```

### Specific Server Details
```
Give me full details of server SQL-PROD-01
What is the CPU and memory of server XYZ?
Who is the application owner of SQL-PROD-42?
Which application is using server SQL-PROD-42?
```

### Combined Filters
```
Show critical production servers with AlwaysOn enabled
List active UAT servers that are clustered
Show production servers with high criticality in London datacenter
```

---

## 12. How to Add a New Tool

When you need Claude to answer questions about new data, follow these steps:

### Step 1 — Write the Python Function
Open `app/tools/inventory_tools.py`. Add a new static method to the `InventoryTools` class:

```python
@staticmethod
def get_hadr_details(server_name: str = None) -> Dict[str, Any]:
    query = """
        SELECT Server_Name, Is_AlwaysON, Listener, Is_Clustered
        FROM MSSQL_InstanceDetails
        WHERE (@server IS NULL OR Server_Name = @server)
    """
    results = db_service.execute_query_inventory(query, params=(server_name,))
    return { 'success': True, 'count': len(results), 'servers': results }
```

### Step 2 — Add the Tool Definition
In the same file, add an entry to `INVENTORY_TOOL_DEFINITIONS`:

```python
{
    "name": "get_hadr_details",
    "description": "Get HA/DR configuration details for servers.
                    Use this when user asks about AlwaysOn, clustering,
                    listeners, or high availability setup.",
    "parameters": {
        "type": "object",
        "properties": {
            "server_name": {
                "type": "string",
                "description": "Optional. Filter by specific server name."
            }
        }
    }
}
```

### Step 3 — Register the Tool
Open `app/routes/chat.py` and add the new tool to the registration block:

```python
ai_service.register_tools({
    'list_mssql_servers':       InventoryTools.list_mssql_servers,
    'get_hadr_details':         InventoryTools.get_hadr_details,   # ← add here
    ...
})
```

### Step 4 — Restart the Application
```
python run.py
```

Claude will now automatically use the new tool when relevant questions are asked.

---

## 13. Troubleshooting Guide

### Problem: "Network error — please check your connection"
**Cause:** Browser cannot reach the Flask server.
**Check:**
- Is the application running? (`python run.py`)
- Is port 5000 accessible from your machine?
- Check firewall rules.

---

### Problem: AI returns "I encountered an error"
**Cause:** Usually the LLM endpoint is unreachable or the API key is wrong.
**Check:**
- Is `ANTHROPIC_BASE_URL` set correctly in `.env`?
- Is `CLAUDE_API_KEY` valid?
- Does the server have network access to the company LLM endpoint?
- Check `logs/app.log` for the exact error.

---

### Problem: AI says "no data found" but data exists in DB
**Cause:** The tool query filters may not match your data exactly.
**Check:**
- Are the values in the DB exactly `Production` / `UAT` / `Development` (case-sensitive)?
- Check `INVENTORY_DB_SERVER` and `INVENTORY_DB_NAME` in `.env`.
- Run the SQL query manually in SSMS to verify data exists.

---

### Problem: Login fails
**Cause:** Wrong password or the Users table is empty.
**Check:**
- Was the `DEFAULT_ADMIN_PASSWORD` set in `.env` before first run?
- Check `AI_AssistanceDB.Users` table for the admin record.

---

### Problem: "Max tool iterations reached"
**Cause:** Claude is calling too many tools for one question.
**Fix:** Increase `MAX_TOOL_ITERATIONS` in `.env` or simplify the question.

---

### Reading the Logs
```
logs/app.log
```
Every request, tool call, and error is logged here. Look for lines starting with `ERROR` or `WARNING` for issues.

---

## 14. Security Considerations

| Area | Control |
|---|---|
| Authentication | JWT token required for all `/api/chat/*` endpoints |
| SQL Injection | All queries use parameterised statements — no string concatenation |
| Input Sanitisation | `Validators.sanitize_sql_input()` applied before search terms reach SQL |
| Secrets | All keys in `.env` — never hardcoded, never committed to source control |
| DB Access | Inventory DB is read-only for the application user |
| LLM Access | Routed through internal company endpoint — no direct internet access |
| Audit Trail | Every question and answer is logged in `AI_AssistanceDB.Conversations` |

---

*End of Document*
