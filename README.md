<div align="center">

<img src="static/images/kotak-logo.png" alt="Kotak Logo" width="90" style="border-radius:50%"/>

# DBA AI Assistant

**An internal AI-powered web application for the Kotak DBA team to query and analyze the MSSQL Server estate using natural language.**

![Python](https://img.shields.io/badge/Python-3.12+-3776AB?style=flat-square&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.0-000000?style=flat-square&logo=flask&logoColor=white)
![MSSQL](https://img.shields.io/badge/SQL_Server-2016+-CC2927?style=flat-square&logo=microsoft-sql-server&logoColor=white)
![Claude AI](https://img.shields.io/badge/Claude_AI-Anthropic-6366f1?style=flat-square)
![License](https://img.shields.io/badge/License-Internal_Use-gray?style=flat-square)
![Status](https://img.shields.io/badge/Status-Production_Ready-10b981?style=flat-square)

</div>

---

## Overview

The **DBA AI Assistant** is an internal web tool that lets any team member ask questions about Kotak's SQL Server inventory in plain English — without needing to contact the DBA team or write SQL queries.

A user types something like _"Show me all production servers with AlwaysOn enabled"_ and the AI figures out which database function to call, executes it safely against the MSSQL inventory, and returns a clean, formatted answer.

---

## Features

- **Natural Language Queries** — Ask questions in plain English, no SQL knowledge needed
- **AI Tool Calling** — Claude AI decides which database function to run based on your question
- **Secure Authentication** — JWT tokens, bcrypt password hashing, session management
- **Conversation History** — Every question and answer is stored and auditable
- **Modern Dark UI** — Glassmorphism design, animated backgrounds, responsive layout
- **Quick Prompts** — One-click buttons for the most common DBA queries
- **Audit Logging** — Full trail of all user actions in the database
- **Multi-Provider AI** — Works with Claude (Anthropic), OpenAI, or Azure OpenAI
- **Production-Ready** — Runs on Waitress WSGI, deployable as a Windows Service

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| **Backend** | Python 3.12, Flask 3.0, Waitress |
| **Frontend** | HTML5, CSS3, Vanilla JavaScript |
| **Database** | Microsoft SQL Server (pyodbc) |
| **AI Provider** | Claude (Anthropic) / OpenAI / Azure OpenAI |
| **Auth** | JWT (PyJWT), bcrypt |
| **Deployment** | Windows Server, NSSM (Windows Service) |

---

## Project Structure

```
kotak-dba-ai-assistant/
│
├── app/                          # Flask application package
│   ├── __init__.py               # App factory, routes, error handlers
│   ├── config.py                 # All config loaded from .env
│   │
│   ├── models/
│   │   ├── user.py               # Auth, JWT, bcrypt
│   │   └── conversation.py       # Chat history, audit logs
│   │
│   ├── routes/
│   │   ├── auth.py               # POST /api/auth/login, /register, /validate
│   │   └── chat.py               # POST /api/chat/message, GET /history
│   │
│   ├── services/
│   │   ├── ai_service.py         # Claude / OpenAI tool-calling orchestration
│   │   └── database_service.py   # pyodbc connection management
│   │
│   ├── tools/
│   │   └── inventory_tools.py    # AI-callable functions (read-only SQL)
│   │
│   └── utils/
│       ├── decorators.py         # @token_required, @handle_errors, etc.
│       ├── logger.py             # Rotating file + coloured console logs
│       └── validators.py         # Input validation, SQL injection prevention
│
├── static/
│   ├── css/style.css             # Modern dark UI styles
│   ├── images/                   # Logo and favicon
│   └── js/
│       ├── auth.js               # Login page logic
│       └── chat.js               # Chat interface logic
│
├── templates/
│   ├── login.html                # Login page
│   └── chat.html                 # Main chat interface
│
├── database/
│   └── init_assistant_db.sql     # Schema for AI_AssistanceDB
│
├── logs/                         # Rotating application logs
├── .env.example                  # Environment variable template
├── requirements.txt              # Python dependencies
├── run.py                        # Entry point (Waitress server)
└── setup.bat                     # One-click Windows setup script
```

---

## How It Works

```
User types question
        │
        ▼
  POST /api/chat/message
        │
        ▼
  Flask validates JWT token
        │
        ▼
  Save question to AI_AssistanceDB
        │
        ▼
  Send question + tool definitions → Claude AI
        │
        ▼
  Claude decides: call list_mssql_servers(environment='Production')
        │
        ▼
  Flask executes Python tool → parameterized SQL → DBA_Inventory
        │
        ▼
  Results returned to Claude
        │
        ▼
  Claude synthesizes natural language answer
        │
        ▼
  Save response + tokens + tools used → AI_AssistanceDB
        │
        ▼
  Return formatted answer to user
```

---

## Available AI Tools

The AI can call these read-only functions against the inventory database:

| Tool | Description |
|------|-------------|
| `list_mssql_servers` | List servers filtered by environment, priority, status, cluster, location |
| `search_servers_by_name` | Search servers by name pattern |
| `get_server_details` | Full details for one specific server |
| `get_inventory_summary` | Count totals across environments, priorities, statuses |
| `get_servers_by_environment` | All servers in Production / UAT / Development |
| `get_critical_servers` | All critical priority instances |

> The LLM never writes or executes raw SQL. It only calls these pre-defined, parameterized Python functions.

---

## Quick Start

### 1. Clone the repo

```bash
git clone https://github.com/kotak/kotak-dba-ai-assistant.git
cd kotak-dba-ai-assistant
```

### 2. Run setup

```bash
setup.bat
```

### 3. Configure environment

```bash
copy .env.example .env
notepad .env
```

Minimum required values:

```ini
SECRET_KEY=<generate: python -c "import secrets; print(secrets.token_hex(32))">
JWT_SECRET_KEY=<generate: python -c "import secrets; print(secrets.token_hex(32))">

INVENTORY_DB_SERVER=localhost
INVENTORY_DB_NAME=DBA_Inventory
INVENTORY_DB_USERNAME=your_db_user
INVENTORY_DB_PASSWORD=your_db_password

ASSISTANT_DB_SERVER=localhost
ASSISTANT_DB_NAME=AI_AssistanceDB
ASSISTANT_DB_USERNAME=your_db_user
ASSISTANT_DB_PASSWORD=your_db_password

AI_PROVIDER=claude
CLAUDE_API_KEY=sk-ant-xxxxxxxx

DEFAULT_ADMIN_PASSWORD=YourStrongPassword@123
```

### 4. Initialize the assistant database

Run in SSMS:
```
database/init_assistant_db.sql
```

### 5. Start the app

```bash
python run.py
```

Open **http://localhost:5000**

---

## API Endpoints

### Authentication

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/auth/login` | Login, returns JWT token |
| `POST` | `/api/auth/register` | Register new user |
| `GET` | `/api/auth/validate` | Validate existing token |

### Chat

| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| `POST` | `/api/chat/message` | Send message, get AI response | ✅ |
| `GET` | `/api/chat/history` | Get conversation history | ✅ |
| `GET` | `/api/chat/statistics` | Get usage stats | ✅ |

### System

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/health` | App + DB health check |
| `GET` | `/favicon.ico` | Favicon |

---

## Databases

### DBA_Inventory (Existing — Read Only)

| Table | Purpose |
|-------|---------|
| `MSSQL_InstanceDetails` | SQL Server inventory — hostnames, versions, environments, clustering, etc. |

### AI_AssistanceDB (Created by this app)

| Table | Purpose |
|-------|---------|
| `Users` | User accounts and authentication |
| `Conversations` | Full chat history with tool call tracking |
| `AuditLogs` | Login, logout, and action audit trail |
| `SystemSettings` | Application configuration |

---

## Environment Variables Reference

| Variable | Required | Description |
|----------|----------|-------------|
| `SECRET_KEY` | ✅ | Flask session secret (min 32 chars) |
| `JWT_SECRET_KEY` | ✅ | JWT signing key (min 32 chars) |
| `INVENTORY_DB_SERVER` | ✅ | Inventory SQL Server hostname |
| `INVENTORY_DB_USERNAME` | ✅ | DB login username |
| `INVENTORY_DB_PASSWORD` | ✅ | DB login password |
| `ASSISTANT_DB_SERVER` | ✅ | Assistant DB SQL Server hostname |
| `ASSISTANT_DB_USERNAME` | ✅ | DB login username |
| `ASSISTANT_DB_PASSWORD` | ✅ | DB login password |
| `AI_PROVIDER` | ✅ | `claude` / `openai` / `azure_openai` |
| `CLAUDE_API_KEY` | If Claude | Anthropic API key |
| `OPENAI_API_KEY` | If OpenAI | OpenAI API key |
| `MAX_TOOL_ITERATIONS` | ❌ | Max AI tool calls per query (default: 5) |
| `QUERY_TIMEOUT_SECONDS` | ❌ | DB query timeout (default: 30) |
| `LOG_LEVEL` | ❌ | `DEBUG` / `INFO` / `WARNING` (default: INFO) |

---

## Deployment as Windows Service

Install **NSSM** then run:

```powershell
$nssm = "C:\Tools\nssm\nssm-2.24\win64\nssm.exe"

& $nssm install DBA_AI_Assistant "D:\AI-Assistant\venv\Scripts\python.exe" "run.py"
& $nssm set DBA_AI_Assistant AppDirectory "D:\AI-Assistant"
& $nssm set DBA_AI_Assistant Start SERVICE_AUTO_START
& $nssm start DBA_AI_Assistant
```

App will now start automatically on every server reboot.

---

## Security

- All credentials stored in `.env` — never committed to source control
- Passwords hashed with **bcrypt** (cost factor 12)
- All routes protected with **JWT Bearer tokens**
- Inventory database accessed as **read-only** (`db_datareader` role only)
- All SQL queries use **parameterized statements** — no raw SQL from LLM
- Input validated and sanitized before every database call
- Full **audit log** of every login and query

---

## Adding New Tools

1. Add a function to `app/tools/inventory_tools.py`
2. Add its JSON schema to `INVENTORY_TOOL_DEFINITIONS`
3. Register it in `app/routes/chat.py`

```python
# Step 1 - in inventory_tools.py
@staticmethod
def get_servers_by_bu(bu_name: str) -> Dict[str, Any]:
    query = "SELECT * FROM MSSQL_InstanceDetails WHERE BU = ?"
    results = db_service.execute_query_inventory(query, params=(bu_name,))
    return {'success': True, 'servers': results, 'count': len(results)}

# Step 2 - add to INVENTORY_TOOL_DEFINITIONS
{
    "name": "get_servers_by_bu",
    "description": "Get all servers belonging to a specific Business Unit.",
    "parameters": {
        "type": "object",
        "properties": {
            "bu_name": {"type": "string", "description": "Business Unit name"}
        },
        "required": ["bu_name"]
    }
}

# Step 3 - register in chat.py
ai_service.register_tools({
    ...
    'get_servers_by_bu': InventoryTools.get_servers_by_bu,
})
```

---

## Troubleshooting

| Problem | Fix |
|---------|-----|
| App won't start | Run `python -c "from app.config import Config; Config.validate()"` to see config errors |
| DB connection fails | Check SQL Server is running, verify `.env` credentials |
| AI not responding | Verify `CLAUDE_API_KEY` is valid and server has internet access |
| Login fails | Confirm `AI_AssistanceDB` schema was initialized and default user was created |
| Favicon not showing | Hard refresh with `Ctrl + Shift + R` |
| Port 5000 in use | Change `PORT=5001` in `.env` |

---

## Contributing

This is an internal Kotak DBA team project.

1. Create a feature branch: `git checkout -b feature/your-feature-name`
2. Make your changes
3. Test locally: `python run.py`
4. Open a pull request against `main`

---

## Team

Maintained by the **Kotak DBA Team**.  
For issues or access requests, contact the DBA team directly.

---

<div align="center">

**Built for Kotak DBA Team** &nbsp;·&nbsp; Internal Use Only &nbsp;·&nbsp; v1.0.0

</div>
