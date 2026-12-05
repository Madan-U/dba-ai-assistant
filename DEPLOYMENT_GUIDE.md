# Production Deployment Guide

This guide covers deploying the DBA AI Assistant to a production Windows Server environment.

## 📋 Pre-Deployment Checklist

- [ ] Windows Server 2016+ with administrator access
- [ ] SQL Server 2016+ installed and running
- [ ] Python 3.12+ installed
- [ ] ODBC Driver 17 for SQL Server installed
- [ ] AI API key obtained (Claude or OpenAI)
- [ ] Network access to SQL Server
- [ ] Firewall rules configured

## 🔧 Production Configuration

### 1. Environment Variables

Create a production `.env` file with these settings:

```ini
# Production Configuration
FLASK_ENV=production
DEBUG=False

# Server Configuration
HOST=0.0.0.0
PORT=5000

# Security Keys (GENERATE NEW KEYS FOR PRODUCTION!)
SECRET_KEY=<64-char-hex-string>
JWT_SECRET_KEY=<64-char-hex-string>
JWT_ACCESS_TOKEN_EXPIRES=7200  # 2 hours

# Database Configuration
INVENTORY_DB_SERVER=your-sql-server.company.com
INVENTORY_DB_NAME=DBA_Inventory
INVENTORY_DB_USERNAME=dba_assistant_app
INVENTORY_DB_PASSWORD=<strong-password>

ASSISTANT_DB_SERVER=your-sql-server.company.com
ASSISTANT_DB_NAME=AI_AssistanceDB
ASSISTANT_DB_USERNAME=dba_assistant_app
ASSISTANT_DB_PASSWORD=<strong-password>

# AI Configuration
AI_PROVIDER=claude
CLAUDE_API_KEY=<your-api-key>
CLAUDE_MODEL=claude-sonnet-4-5-20250929
CLAUDE_MAX_TOKENS=4096

# Tool Settings
MAX_TOOL_ITERATIONS=5
QUERY_TIMEOUT_SECONDS=30
MAX_RESULTS_PER_QUERY=1000

# Logging
LOG_LEVEL=INFO
LOG_FILE=logs/app.log
LOG_MAX_BYTES=10485760  # 10MB
LOG_BACKUP_COUNT=10

# Default Admin
DEFAULT_ADMIN_USERNAME=admin
DEFAULT_ADMIN_PASSWORD=<change-after-first-login>
DEFAULT_ADMIN_EMAIL=dba-team@company.com
```

### 2. Generate Production Keys

```powershell
# Run in PowerShell
python -c "import secrets; print('SECRET_KEY=' + secrets.token_hex(32))"
python -c "import secrets; print('JWT_SECRET_KEY=' + secrets.token_hex(32))"
```

Copy the generated keys to your `.env` file.

## 🗄️ Database Setup

### Step 1: Create Application Database User

```sql
-- Create login with strong password
USE [master]
GO

CREATE LOGIN [dba_assistant_app] WITH PASSWORD = N'<GenerateStrongPassword123!>';
GO

-- Grant read-only access to Inventory database
USE [DBA_Inventory]
GO
CREATE USER [dba_assistant_app] FOR LOGIN [dba_assistant_app];
ALTER ROLE [db_datareader] ADD MEMBER [dba_assistant_app];
GO

-- Grant read/write access to Assistant database
USE [AI_AssistanceDB]
GO
CREATE USER [dba_assistant_app] FOR LOGIN [dba_assistant_app];
ALTER ROLE [db_datareader] ADD MEMBER [dba_assistant_app];
ALTER ROLE [db_datawriter] ADD MEMBER [dba_assistant_app];
GO
```

### Step 2: Initialize AI_AssistanceDB

```sql
-- Run from SSMS or sqlcmd
:r D:\AI-Assistant\database\init_assistant_db.sql
```

### Step 3: Verify Tables

```sql
USE [AI_AssistanceDB]
GO

-- Should show: Users, Conversations, AuditLogs, SystemSettings
SELECT name FROM sys.tables ORDER BY name;
GO
```

## 🚀 Deployment Options

### Option 1: Windows Service (Recommended)

Using NSSM (Non-Sucking Service Manager):

#### Install NSSM

```powershell
# Download NSSM from https://nssm.cc/download
# Extract to C:\Tools\nssm

# Add to PATH or use full path
```

#### Install as Service

```powershell
# Open Command Prompt as Administrator
cd D:\AI-Assistant

# Install service
C:\Tools\nssm\nssm.exe install DBA_AI_Assistant ^
  "D:\AI-Assistant\venv\Scripts\python.exe" ^
  "D:\AI-Assistant\run.py"

# Configure service
nssm set DBA_AI_Assistant AppDirectory "D:\AI-Assistant"
nssm set DBA_AI_Assistant DisplayName "DBA AI Assistant"
nssm set DBA_AI_Assistant Description "AI-Powered Database Assistant for SQL Server Management"
nssm set DBA_AI_Assistant Start SERVICE_AUTO_START

# Configure logging
nssm set DBA_AI_Assistant AppStdout "D:\AI-Assistant\logs\service-stdout.log"
nssm set DBA_AI_Assistant AppStderr "D:\AI-Assistant\logs\service-stderr.log"
nssm set DBA_AI_Assistant AppRotateFiles 1
nssm set DBA_AI_Assistant AppRotateBytes 10485760

# Start service
nssm start DBA_AI_Assistant

# Check status
nssm status DBA_AI_Assistant
```

#### Service Management Commands

```powershell
# Start service
net start DBA_AI_Assistant

# Stop service
net stop DBA_AI_Assistant

# Restart service
net stop DBA_AI_Assistant && net start DBA_AI_Assistant

# View service details
sc query DBA_AI_Assistant

# Remove service (if needed)
nssm remove DBA_AI_Assistant confirm
```

### Option 2: IIS Reverse Proxy

Configure IIS as a reverse proxy to the Flask application:

#### Install IIS Components

1. Open **Server Manager**
2. Add Roles and Features
3. Install:
   - Web Server (IIS)
   - Application Development → WebSocket Protocol
   - Install URL Rewrite module from: https://www.iis.net/downloads/microsoft/url-rewrite
   - Install Application Request Routing from: https://www.iis.net/downloads/microsoft/application-request-routing

#### Configure Reverse Proxy

Create `web.config` in IIS site root:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<configuration>
    <system.webServer>
        <rewrite>
            <rules>
                <rule name="ReverseProxyInboundRule" stopProcessing="true">
                    <match url="(.*)" />
                    <action type="Rewrite" url="http://localhost:5000/{R:1}" />
                </rule>
            </rules>
        </rewrite>
        <httpErrors errorMode="Detailed" />
    </system.webServer>
</configuration>
```

#### Configure SSL Certificate

1. Obtain SSL certificate for your domain
2. Bind certificate to IIS site
3. Update application URL to use HTTPS

### Option 3: Scheduled Task

For less critical deployments:

```powershell
# Create scheduled task to start on boot
$action = New-ScheduledTaskAction -Execute "D:\AI-Assistant\venv\Scripts\python.exe" -Argument "D:\AI-Assistant\run.py" -WorkingDirectory "D:\AI-Assistant"
$trigger = New-ScheduledTaskTrigger -AtStartup
$principal = New-ScheduledTaskPrincipal -UserId "NT AUTHORITY\SYSTEM" -LogonType ServiceAccount -RunLevel Highest
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable

Register-ScheduledTask -TaskName "DBA_AI_Assistant" -Action $action -Trigger $trigger -Principal $principal -Settings $settings
```

## 🔒 Security Hardening

### 1. Firewall Configuration

```powershell
# Allow only internal network access
New-NetFirewallRule -DisplayName "DBA AI Assistant" -Direction Inbound -LocalPort 5000 -Protocol TCP -Action Allow -RemoteAddress 192.168.0.0/16
```

### 2. File System Permissions

```powershell
# Restrict access to application directory
$acl = Get-Acl "D:\AI-Assistant"
$acl.SetAccessRuleProtection($true, $false)

# Add administrators
$adminRule = New-Object System.Security.AccessControl.FileSystemAccessRule("BUILTIN\Administrators","FullControl","ContainerInherit,ObjectInherit","None","Allow")
$acl.AddAccessRule($adminRule)

# Add service account (if using Windows Service)
$serviceRule = New-Object System.Security.AccessControl.FileSystemAccessRule("NT AUTHORITY\SYSTEM","Modify","ContainerInherit,ObjectInherit","None","Allow")
$acl.AddAccessRule($serviceRule)

Set-Acl "D:\AI-Assistant" $acl
```

### 3. Secure .env File

```powershell
# Restrict .env file access
$envAcl = Get-Acl "D:\AI-Assistant\.env"
$envAcl.SetAccessRuleProtection($true, $false)
$adminRule = New-Object System.Security.AccessControl.FileSystemAccessRule("BUILTIN\Administrators","FullControl","Allow")
$envAcl.AddAccessRule($adminRule)
Set-Acl "D:\AI-Assistant\.env" $envAcl
```

## 📊 Monitoring & Maintenance

### Application Logs

Monitor application logs regularly:

```powershell
# View latest logs
Get-Content "D:\AI-Assistant\logs\app.log" -Tail 50 -Wait

# Search for errors
Select-String -Path "D:\AI-Assistant\logs\app.log" -Pattern "ERROR" | Select-Object -Last 20
```

### Database Maintenance

```sql
-- Check conversation history size
USE [AI_AssistanceDB]
GO

SELECT
    COUNT(*) as TotalConversations,
    MIN(CreatedDate) as FirstConversation,
    MAX(CreatedDate) as LastConversation,
    SUM(CASE WHEN Status = 'failed' THEN 1 ELSE 0 END) as FailedConversations
FROM Conversations;
GO

-- Archive old conversations (older than 90 days)
-- Create archive table first
SELECT *
INTO Conversations_Archive_2026Q1
FROM Conversations
WHERE CreatedDate < DATEADD(day, -90, GETDATE());

DELETE FROM Conversations
WHERE CreatedDate < DATEADD(day, -90, GETDATE());
GO
```

### Health Checks

Create a monitoring script:

```powershell
# health-check.ps1
$url = "http://localhost:5000/api/health"

try {
    $response = Invoke-RestMethod -Uri $url -Method Get -TimeoutSec 10
    if ($response.status -eq "healthy") {
        Write-Host "✅ Application is healthy" -ForegroundColor Green
        exit 0
    } else {
        Write-Host "⚠️ Application is degraded" -ForegroundColor Yellow
        exit 1
    }
} catch {
    Write-Host "❌ Application is down: $_" -ForegroundColor Red
    exit 2
}
```

Schedule health check:

```powershell
# Run every 5 minutes
$action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-File D:\AI-Assistant\health-check.ps1"
$trigger = New-ScheduledTaskTrigger -Once -At (Get-Date) -RepetitionInterval (New-TimeSpan -Minutes 5)
Register-ScheduledTask -TaskName "DBA_AI_Health_Check" -Action $action -Trigger $trigger
```

## 🔄 Updates & Rollback

### Update Procedure

1. **Backup current installation**:
   ```powershell
   Copy-Item "D:\AI-Assistant" "D:\AI-Assistant.backup.$(Get-Date -Format 'yyyyMMdd')" -Recurse
   ```

2. **Stop service**:
   ```powershell
   net stop DBA_AI_Assistant
   ```

3. **Apply updates**:
   ```powershell
   cd D:\AI-Assistant
   git pull  # or extract new version
   venv\Scripts\activate
   pip install -r requirements.txt --upgrade
   ```

4. **Test configuration**:
   ```powershell
   python -c "from app.config import Config; Config.validate()"
   ```

5. **Start service**:
   ```powershell
   net start DBA_AI_Assistant
   ```

6. **Verify health**:
   ```powershell
   powershell -File health-check.ps1
   ```

### Rollback Procedure

```powershell
# Stop service
net stop DBA_AI_Assistant

# Restore backup
Remove-Item "D:\AI-Assistant" -Recurse -Force
Copy-Item "D:\AI-Assistant.backup.20261204" "D:\AI-Assistant" -Recurse

# Start service
net start DBA_AI_Assistant
```

## 🚨 Troubleshooting

### Service Won't Start

```powershell
# Check service logs
Get-Content "D:\AI-Assistant\logs\service-stderr.log" -Tail 50

# Check Windows Event Log
Get-EventLog -LogName Application -Source "DBA_AI_Assistant" -Newest 20
```

### Database Connection Issues

```powershell
# Test database connectivity
python -c "from app.services.database_service import db_service; print(db_service.test_connections())"
```

### Performance Issues

```sql
-- Check slow queries
USE [AI_AssistanceDB]
GO

SELECT TOP 20
    UserQuestion,
    ExecutionTimeMs,
    TokensUsed,
    CreatedDate
FROM Conversations
WHERE Status = 'completed'
ORDER BY ExecutionTimeMs DESC;
GO
```

## 📞 Support

For production issues:

1. Check logs: `D:\AI-Assistant\logs\app.log`
2. Check database connectivity
3. Verify AI API key is valid
4. Contact: DBA Team / System Administrator

---

**Last Updated**: 2026-12-04  
**Version**: 1.0.0
