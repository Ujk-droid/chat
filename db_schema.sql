-- Database schema for ai_tasks table
-- This table stores processed emails with AI analysis

CREATE TABLE IF NOT EXISTS ai_tasks (
    id SERIAL PRIMARY KEY,
    source VARCHAR(50) NOT NULL,           -- Source of the task (e.g., 'gmail')
    sender TEXT NOT NULL,                  -- Email sender
    content TEXT NOT NULL,                 -- Full email content
    ai_summary TEXT,                       -- AI-generated summary
    priority VARCHAR(10) DEFAULT 'Medium', -- Priority level (High/Medium/Low)
    status VARCHAR(20) DEFAULT 'inbox',    -- Task status
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Index for faster queries
CREATE INDEX IF NOT EXISTS idx_ai_tasks_source_created ON ai_tasks(source, created_at);
CREATE INDEX IF NOT EXISTS idx_ai_tasks_priority ON ai_tasks(priority);
CREATE INDEX IF NOT EXISTS idx_ai_tasks_status ON ai_tasks(status);