-- ============================================================
-- AI Assistant Database - Schema Initialization
-- ============================================================
-- Database: AI_AssistanceDB
-- Purpose: Store users, conversations, and audit logs
-- ============================================================

USE [master]
GO

-- Create database if not exists
IF NOT EXISTS (SELECT name FROM sys.databases WHERE name = 'AI_AssistanceDB')
BEGIN
    CREATE DATABASE [AI_AssistanceDB]
    PRINT 'Database AI_AssistanceDB created successfully.'
END
ELSE
BEGIN
    PRINT 'Database AI_AssistanceDB already exists.'
END
GO

USE [AI_AssistanceDB]
GO

-- ============================================================
-- Table: Users
-- ============================================================
IF NOT EXISTS (SELECT * FROM sys.objects WHERE object_id = OBJECT_ID(N'[dbo].[Users]') AND type in (N'U'))
BEGIN
    CREATE TABLE [dbo].[Users] (
        [UserID] INT IDENTITY(1,1) PRIMARY KEY,
        [Username] NVARCHAR(50) NOT NULL UNIQUE,
        [Email] NVARCHAR(100) NOT NULL UNIQUE,
        [PasswordHash] NVARCHAR(255) NOT NULL,
        [FullName] NVARCHAR(100) NULL,
        [Role] NVARCHAR(20) NOT NULL DEFAULT 'user', -- admin, user
        [IsActive] BIT NOT NULL DEFAULT 1,
        [CreatedDate] DATETIME NOT NULL DEFAULT GETDATE(),
        [LastLoginDate] DATETIME NULL,
        [CreatedBy] NVARCHAR(50) NULL,
        [ModifiedDate] DATETIME NULL,
        [ModifiedBy] NVARCHAR(50) NULL
    )

    CREATE INDEX IX_Users_Username ON [dbo].[Users]([Username])
    CREATE INDEX IX_Users_Email ON [dbo].[Users]([Email])

    PRINT 'Table Users created successfully.'
END
GO

-- ============================================================
-- Table: Conversations
-- ============================================================
IF NOT EXISTS (SELECT * FROM sys.objects WHERE object_id = OBJECT_ID(N'[dbo].[Conversations]') AND type in (N'U'))
BEGIN
    CREATE TABLE [dbo].[Conversations] (
        [ConversationID] INT IDENTITY(1,1) PRIMARY KEY,
        [UserID] INT NOT NULL,
        [SessionID] NVARCHAR(100) NOT NULL,
        [UserQuestion] NVARCHAR(MAX) NOT NULL,
        [AIResponse] NVARCHAR(MAX) NULL,
        [ToolsCalled] NVARCHAR(MAX) NULL, -- JSON array of tools executed
        [ExecutionTimeMs] INT NULL,
        [TokensUsed] INT NULL,
        [Status] NVARCHAR(20) NOT NULL DEFAULT 'completed', -- pending, completed, failed
        [ErrorMessage] NVARCHAR(MAX) NULL,
        [CreatedDate] DATETIME NOT NULL DEFAULT GETDATE(),
        [IPAddress] NVARCHAR(50) NULL,
        [UserAgent] NVARCHAR(500) NULL,

        CONSTRAINT FK_Conversations_Users FOREIGN KEY ([UserID])
            REFERENCES [dbo].[Users]([UserID])
    )

    CREATE INDEX IX_Conversations_UserID ON [dbo].[Conversations]([UserID])
    CREATE INDEX IX_Conversations_SessionID ON [dbo].[Conversations]([SessionID])
    CREATE INDEX IX_Conversations_CreatedDate ON [dbo].[Conversations]([CreatedDate])

    PRINT 'Table Conversations created successfully.'
END
GO

-- ============================================================
-- Table: AuditLogs
-- ============================================================
IF NOT EXISTS (SELECT * FROM sys.objects WHERE object_id = OBJECT_ID(N'[dbo].[AuditLogs]') AND type in (N'U'))
BEGIN
    CREATE TABLE [dbo].[AuditLogs] (
        [AuditID] INT IDENTITY(1,1) PRIMARY KEY,
        [UserID] INT NULL,
        [Action] NVARCHAR(100) NOT NULL, -- login, logout, query, error, etc.
        [EntityType] NVARCHAR(50) NULL, -- user, conversation, etc.
        [EntityID] INT NULL,
        [Description] NVARCHAR(MAX) NULL,
        [IPAddress] NVARCHAR(50) NULL,
        [CreatedDate] DATETIME NOT NULL DEFAULT GETDATE()
    )

    CREATE INDEX IX_AuditLogs_UserID ON [dbo].[AuditLogs]([UserID])
    CREATE INDEX IX_AuditLogs_CreatedDate ON [dbo].[AuditLogs]([CreatedDate])
    CREATE INDEX IX_AuditLogs_Action ON [dbo].[AuditLogs]([Action])

    PRINT 'Table AuditLogs created successfully.'
END
GO

-- ============================================================
-- Table: SystemSettings
-- ============================================================
IF NOT EXISTS (SELECT * FROM sys.objects WHERE object_id = OBJECT_ID(N'[dbo].[SystemSettings]') AND type in (N'U'))
BEGIN
    CREATE TABLE [dbo].[SystemSettings] (
        [SettingID] INT IDENTITY(1,1) PRIMARY KEY,
        [SettingKey] NVARCHAR(100) NOT NULL UNIQUE,
        [SettingValue] NVARCHAR(MAX) NULL,
        [Description] NVARCHAR(500) NULL,
        [ModifiedDate] DATETIME NOT NULL DEFAULT GETDATE(),
        [ModifiedBy] NVARCHAR(50) NULL
    )

    PRINT 'Table SystemSettings created successfully.'
END
GO

-- ============================================================
-- Insert Default System Settings
-- ============================================================
IF NOT EXISTS (SELECT * FROM [dbo].[SystemSettings] WHERE [SettingKey] = 'APP_VERSION')
BEGIN
    INSERT INTO [dbo].[SystemSettings] ([SettingKey], [SettingValue], [Description])
    VALUES ('APP_VERSION', '1.0.0', 'Application version')
END

IF NOT EXISTS (SELECT * FROM [dbo].[SystemSettings] WHERE [SettingKey] = 'MAINTENANCE_MODE')
BEGIN
    INSERT INTO [dbo].[SystemSettings] ([SettingKey], [SettingValue], [Description])
    VALUES ('MAINTENANCE_MODE', 'false', 'Enable/disable maintenance mode')
END
GO

PRINT '============================================================'
PRINT 'AI_AssistanceDB Schema Initialization Complete!'
PRINT '============================================================'
PRINT 'Next Steps:'
PRINT '1. Run the application to create default admin user'
PRINT '2. Change default admin password after first login'
PRINT '============================================================'
GO
