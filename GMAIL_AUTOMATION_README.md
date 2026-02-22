# Unified Gmail Automation for Digital FTE

This script consolidates the functionality from both `gmail_connector.py` and `gmail_watcher.py`, using Google Gmail API (OAuth2) exclusively for stable email automation.

## Features

- OAuth2 authentication with token refresh
- Email monitoring and processing
- PostgreSQL connection pooling for efficient database operations
- AI-driven task processing with OpenAI/Claude integration
- Automatic priority classification (High/Medium/Low)
- Obsidian Vault integration for HITL support
- Logging and error handling
- Configurable polling intervals
- Support for reading and marking emails as read
- Improved handling of various email encodings (UTF-8, ISO-8859-1, etc.)

## Setup

1. Enable Gmail API in Google Cloud Console
2. Create OAuth 2.0 credentials (Desktop app)
3. Download `credentials.json` to this directory
4. Install required packages: 
   ```bash
   pip install google-api-python-client google-auth-httplib2 google-auth-oauthlib psycopg2-binary python-dotenv
   # Optional: for AI features
   pip install openai anthropic
   ```
5. Set up your `.env` file with the following variables:
   ```
   DATABASE_URL=your_postgresql_connection_string
   GMAIL_USER=your_gmail_address
   OPENAI_API_KEY=your_openai_api_key  # Optional
   CLAUDE_API_KEY=your_anthropic_api_key  # Optional
   ```

## Database Schema

Before running the script, ensure your database has the required table:

```sql
-- From db_schema.sql
CREATE TABLE IF NOT EXISTS ai_tasks (
    id SERIAL PRIMARY KEY,
    source VARCHAR(50) NOT NULL,
    sender TEXT NOT NULL,
    content TEXT NOT NULL,
    ai_summary TEXT,
    priority VARCHAR(10) DEFAULT 'Medium',
    status VARCHAR(20) DEFAULT 'inbox',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_ai_tasks_source_created ON ai_tasks(source, created_at);
CREATE INDEX IF NOT EXISTS idx_ai_tasks_priority ON ai_tasks(priority);
CREATE INDEX IF NOT EXISTS idx_ai_tasks_status ON ai_tasks(status);
```

## Usage

### Run continuously with polling:
```bash
python gmail_automation.py --interval 30
```

### Run once to process new emails:
```bash
python gmail_automation.py --once
```

### Custom credentials file:
```bash
python gmail_automation.py --credentials /path/to/your/credentials.json --interval 45
```

## Authentication

The first time you run the script, it will open a browser window for you to authenticate with your Google account. After successful authentication, a `token.pickle` file will be created to store your credentials for future use.

## AI Integration

The script attempts to use OpenAI or Claude to generate summaries and classify priorities. If neither is available, it falls back to keyword-based classification.

## Obsidian Integration

For each processed email, the script creates a markdown file in the `vault/Needs_Action` directory with:
- Email metadata
- AI summary and priority
- Original content
- Action items
- Tags

## Logging

Logs are stored in the `logs/` directory with daily log files. The script logs all email processing activities and any errors that occur.

## Scopes Used

The script uses the following OAuth2 scopes:
- `https://www.googleapis.com/auth/gmail.readonly` - Read emails
- `https://www.googleapis.com/auth/gmail.modify` - Modify labels, mark as read
- `https://www.googleapis.com/auth/gmail.compose` - Compose/send emails
- `https://www.googleapis.com/auth/gmail.send` - Send emails

## Error Handling

The script implements bulletproof error handling:
- Connection pooling for database operations
- Graceful handling of various email encodings
- Continues processing if individual emails fail
- Automatic token refresh for Gmail API