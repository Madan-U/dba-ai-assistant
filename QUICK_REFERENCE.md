# Quick Reference Guide

## 🚀 Quick Start (5 Minutes)

### 1. Setup Environment
```bash
# Run setup script
cd D:\AI-Assistant
setup.bat
```

### 2. Configure Application
```bash
# Edit .env file
notepad .env
```

**Required Configuration**:
```ini
# Generate these:
SECRET_KEY=<run: python -c "import secrets; print(secrets.token_hex(32))">
JWT_SECRET_KEY=<run: python -c "import secrets; print(secrets.token_hex(32))">

# Your database:
INVENTORY_DB_SERVER=localhost
INVENTORY_DB_USERNAME=your_user
INVENTORY_DB_PASSWORD=your_password

ASSISTANT_DB_SERVER=localhost
ASSISTANT_DB_USERNAME=your_user
ASSISTANT_DB_PASSWORD=your_password

# Your AI API key:
AI_PROVIDER=claude
CLAUDE_API_KEY=sk-ant-xxxxx
```

### 3. Initialize Database
```sql
-- Run in SQL Server Management Studio
:r D:\AI-Assistant\database\init_assistant_db.sql
```

### 4. Start Application
```bash
python run.py
```

### 5. Access Application
Open browser: **http://localhost:5000**

Default login:
- Username: `admin`
- Password: (from `.env` - `DEFAULT_ADMIN_PASSWORD`)

---

## 📋 Common Commands

### Application Management
```bash
# Start application
python run.py

# Start with virtual environment
venv\Scripts\activate
python run.py

# View logs
type logs\app.log

# Follow logs (PowerShell)
Get-Content logs\app.log -Wait -Tail 50
```

### Service Management (if installed as Windows Service)
```powershell
# Start service
net start DBA_AI_Assistant

# Stop service
net stop DBA_AI_Assistant

# Check status
sc query DBA_AI_Assistant

# View service logs
type logs\service-stderr.log
```

### Database Queries
```sql
-- Check users
USE AI_AssistanceDB
SELECT * FROM Users

-- Check conversations
SELECT TOP 10 * FROM Conversations ORDER BY CreatedDate DESC

-- Get statistics
SELECT
    COUNT(*) as Total,
    AVG(ExecutionTimeMs) as AvgTime,
    SUM(TokensUsed) as TotalTokens
FROM Conversations
WHERE Status = 'completed'
```

---

## 🔧 Configuration Quick Reference

### Environment Variables
| Variable | Required | Description |
|----------|----------|-------------|
| `SECRET_KEY` | ✅ | Flask secret key (64 chars) |
| `JWT_SECRET_KEY` | ✅ | JWT signing key (64 chars) |
| `INVENTORY_DB_SERVER` | ✅ | Inventory database server |
| `INVENTORY_DB_USERNAME` | ✅ | Database username |
| `INVENTORY_DB_PASSWORD` | ✅ | Database password |
| `ASSISTANT_DB_SERVER` | ✅ | Assistant database server |
| `ASSISTANT_DB_USERNAME` | ✅ | Database username |
| `ASSISTANT_DB_PASSWORD` | ✅ | Database password |
| `AI_PROVIDER` | ✅ | claude / openai / azure_openai |
| `CLAUDE_API_KEY` | If Claude | Claude API key |
| `OPENAI_API_KEY` | If OpenAI | OpenAI API key |

### Default Ports
- Application: `5000`
- SQL Server: `1433`

---

## 💬 Sample Questions

### Inventory Queries
```
"Show me all production SQL servers"
"List critical priority instances"
"Find servers with AlwaysOn enabled"
"Get inventory summary"
"Search for servers with DB01"
"Show me all clustered instances in UAT"
"List servers in location Dallas"
"Get details for server SQL-PROD-01"
```

### Quick Actions (Buttons)
- 📊 Production Servers
- 🚨 Critical Servers
- 📈 Inventory Summary
- 🔄 AlwaysOn Servers

---

## 🔍 Troubleshooting Quick Fixes

### Application Won't Start
```bash
# Check configuration
python -c "from app.config import Config; Config.validate()"

# Check Python version
python --version  # Should be 3.12+

# Check dependencies
pip list

# Reinstall dependencies
pip install -r requirements.txt --force-reinstall
```

### Can't Connect to Database
```bash
# Test database connection
python -c "from app.services.database_service import db_service; print(db_service.test_connections())"

# Check ODBC driver
odbcad32

# Test SQL connection (PowerShell)
Test-NetConnection -ComputerName localhost -Port 1433
```

### Login Not Working
```sql
-- Reset admin password
USE AI_AssistanceDB
SELECT * FROM Users WHERE Username = 'admin'

-- If needed, delete and restart app to recreate
DELETE FROM Users WHERE Username = 'admin'
```

### AI Not Responding
```bash
# Check API key
python -c "from app.config import Config; print('API Key:', Config.CLAUDE_API_KEY[:10] + '...')"

# Check internet connectivity
ping api.anthropic.com

# View detailed errors
type logs\app.log | findstr ERROR
```

---

## 📊 API Endpoints Reference

### Authentication
```http
POST /api/auth/login
Content-Type: application/json
{
  "username": "admin",
  "password": "password"
}

POST /api/auth/register
Content-Type: application/json
{
  "username": "newuser",
  "email": "user@example.com",
  "password": "SecurePass123!"
}

GET /api/auth/validate
Authorization: Bearer <token>
```

### Chat
```http
POST /api/chat/message
Authorization: Bearer <token>
Content-Type: application/json
{
  "message": "Show me all production servers",
  "session_id": "optional-session-id"
}

GET /api/chat/history
Authorization: Bearer <token>
?session_id=optional&limit=50

GET /api/chat/statistics
Authorization: Bearer <token>
```

### Health Checks
```http
GET /api/health
GET /api/auth/health
GET /api/chat/health
```

---

## 🔐 Security Checklist

- [ ] Changed default admin password
- [ ] Generated unique SECRET_KEY (64+ chars)
- [ ] Generated unique JWT_SECRET_KEY (64+ chars)
- [ ] Database user has minimal permissions
- [ ] .env file is not in version control
- [ ] Firewall configured for internal network only
- [ ] SSL certificate configured (production)
- [ ] Regular log reviews scheduled

---

## 📁 Important Files

### Configuration
- `.env` - Environment variables (**DO NOT COMMIT**)
- `app/config.py` - Configuration validation
- `requirements.txt` - Python dependencies

### Code
- `run.py` - Application entry point
- `app/__init__.py` - Flask app factory
- `app/routes/` - API endpoints
- `app/services/` - Business logic
- `app/tools/` - AI-callable functions

### Frontend
- `templates/login.html` - Login page
- `templates/chat.html` - Chat interface
- `static/css/style.css` - Styles
- `static/js/auth.js` - Login logic
- `static/js/chat.js` - Chat logic

### Database
- `database/init_assistant_db.sql` - Schema
- `logs/app.log` - Application logs

---

## 📞 Quick Help

### Get Application Status
```powershell
# Health check
Invoke-RestMethod -Uri "http://localhost:5000/api/health" -Method Get

# View recent logs
Get-Content logs\app.log -Tail 20

# Check service (if installed)
Get-Service DBA_AI_Assistant
```

### Common Error Messages

| Error | Solution |
|-------|----------|
| "Configuration Errors" | Check `.env` file, all required values set |
| "Failed to connect to database" | Check DB credentials, SQL Server running |
| "AI client initialization failed" | Check API key, internet connectivity |
| "Invalid token" | Re-login, token may have expired |
| "Module not found" | Run `pip install -r requirements.txt` |

---

## 🎯 Performance Tips

### Optimize Queries
- Use specific filters instead of listing all servers
- Limit results with environment filters
- Use search for specific servers

### Monitor Resources
```sql
-- Check conversation count
SELECT COUNT(*) FROM AI_AssistanceDB.dbo.Conversations

-- Archive old data (>90 days)
-- See DEPLOYMENT_GUIDE.md for archive script
```

### Token Usage
- Monitor token usage in statistics
- More complex queries = more tokens
- Consider query caching for frequent questions

---

## 📚 More Documentation

- **README.md** - Full installation guide
- **DEPLOYMENT_GUIDE.md** - Production deployment
- **PROJECT_SUMMARY.md** - What was built
- **QUICK_REFERENCE.md** - This file

---

**Version**: 1.0.0  
**Last Updated**: 2026-12-04
