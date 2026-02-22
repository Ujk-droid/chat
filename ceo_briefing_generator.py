#!/usr/bin/env python3
"""
CEO Briefing Generator
======================
Generates weekly Monday Morning Briefing from completed tasks in the Obsidian vault
and accounting data.

Features:
    1. Audits completed tasks from Done folder
    2. Reads accounting data from vault/Accounting
    3. Generates Monday Morning Briefing in vault/Briefings
"""

import os
import sys
import re
import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional
from dotenv import load_dotenv

load_dotenv()

# Configuration
VAULT_DIR = Path(os.getenv("VAULT_PATH", Path(__file__).parent / "vault")).resolve()
DONE_DIR = VAULT_DIR / "Done"
ACCOUNTING_DIR = VAULT_DIR / "Accounting"
BRIEFINGS_DIR = VAULT_DIR / "Briefings"
LOGS_DIR = VAULT_DIR / "Logs"

# Ensure directories exist
for dir_path in [DONE_DIR, ACCOUNTING_DIR, BRIEFINGS_DIR, LOGS_DIR]:
    dir_path.mkdir(parents=True, exist_ok=True)


def parse_accounting_data() -> Dict[str, Any]:
    """
    Parse accounting data from vault/Accounting.
    Looks for revenue and expense information.
    """
    accounting_data = {
        'revenue': 0,
        'expenses': 0,
        'transactions': []
    }

    # Look for accounting files in the Accounting directory
    for file_path in ACCOUNTING_DIR.glob("*.md"):
        try:
            content = file_path.read_text(encoding='utf-8')
            
            # Look for revenue and expense patterns
            # This could be more sophisticated depending on the format of accounting files
            revenue_matches = re.findall(r'(?:revenue|income|sales):\s*\$?([\d,]+\.?\d*)', content, re.IGNORECASE)
            expense_matches = re.findall(r'(?:expense|cost|payment):\s*\$?([\d,]+\.?\d*)', content, re.IGNORECASE)
            
            for rev in revenue_matches:
                accounting_data['revenue'] += float(rev.replace(',', ''))
            
            for exp in expense_matches:
                accounting_data['expenses'] += float(exp.replace(',', ''))
                
            # Also look for transaction-like entries
            transaction_pattern = r'(\d{4}-\d{2}-\d{2}).*?(?:revenue|income|expense|cost|payment).*?\$?([\d,]+\.?\d*)'
            transactions = re.findall(transaction_pattern, content, re.IGNORECASE)
            for date, amount in transactions:
                accounting_data['transactions'].append({
                    'date': date,
                    'amount': float(amount.replace(',', '')),
                    'type': 'revenue' if any(word in content.lower() for word in ['revenue', 'income', 'sales']) else 'expense'
                })
                
        except Exception as e:
            print(f"Warning: Error parsing accounting file {file_path.name}: {e}")
            continue

    return accounting_data


def analyze_completed_tasks(days_back: int = 7) -> Dict[str, Any]:
    """
    Analyze tasks in the Done folder for the specified number of days back.
    """
    start_date = datetime.now() - timedelta(days=days_back)
    tasks = []

    if not DONE_DIR.exists():
        print(f"Warning: Done directory not found at {DONE_DIR}")
        return {'total_completed': 0, 'by_source': {}, 'by_type': {}, 'by_priority': {}, 'tasks': []}

    for file_path in DONE_DIR.glob("*.md"):
        if file_path.name == '.gitkeep':
            continue

        try:
            # Check file modification time to see if it's within our date range
            mod_time = datetime.fromtimestamp(file_path.stat().st_mtime)
            if mod_time.date() < start_date.date():
                continue

            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            # Parse frontmatter
            frontmatter = _parse_frontmatter(content)

            # Extract title
            title_match = re.search(r'^#\s+(.+)$', content, re.MULTILINE)
            title = title_match.group(1) if title_match else file_path.stem

            # Determine completion date from frontmatter or file modification time
            completed_date = frontmatter.get('completed', frontmatter.get('created', mod_time.strftime('%Y-%m-%d')))

            tasks.append({
                'file': file_path.name,
                'title': title,
                'source': frontmatter.get('source', 'unknown'),
                'type': frontmatter.get('type', 'general'),
                'priority': frontmatter.get('priority', 'medium'),
                'created': frontmatter.get('created', ''),
                'completed': completed_date,
                'mod_time': mod_time
            })

        except Exception as e:
            print(f"Warning: Error parsing {file_path.name}: {e}")
            continue

    # Categorize tasks
    by_source = {}
    by_type = {}
    by_priority = {}

    for task in tasks:
        source = task['source']
        by_source[source] = by_source.get(source, 0) + 1

        task_type = task['type']
        by_type[task_type] = by_type.get(task_type, 0) + 1

        priority = task['priority']
        by_priority[priority] = by_priority.get(priority, 0) + 1

    return {
        'total_completed': len(tasks),
        'by_source': by_source,
        'by_type': by_type,
        'by_priority': by_priority,
        'tasks': tasks
    }


def _parse_frontmatter(content: str) -> Dict[str, str]:
    """Extract YAML-like frontmatter from markdown."""
    frontmatter = {}

    if content.startswith('---'):
        fm_end = content.find('---', 3)
        if fm_end > 0:
            fm_text = content[3:fm_end]
            for line in fm_text.strip().split('\n'):
                if ':' in line:
                    key, value = line.split(':', 1)
                    frontmatter[key.strip()] = value.strip().strip('"').strip("'")

    return frontmatter


def generate_monday_briefing(accounting: Dict[str, Any], tasks: Dict[str, Any], period_start: str, period_end: str) -> str:
    """Generate the Monday Morning Briefing markdown document."""

    today = datetime.now().strftime('%Y-%m-%d')
    generated_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    # Extract key metrics
    revenue = accounting.get('revenue', 0)
    expenses = accounting.get('expenses', 0)
    net_profit = revenue - expenses
    tasks_completed = tasks.get('total_completed', 0)

    # Determine overall status
    if net_profit > 0 and tasks_completed > 0:
        status_emoji = "🟢"
        status_text = "Healthy"
    elif net_profit >= 0 or tasks_completed > 0:
        status_emoji = "🟡"
        status_text = "Steady"
    else:
        status_emoji = "🔴"
        status_text = "Needs Attention"

    # Build the briefing
    briefing = f"""---
generated: {generated_time}
period_start: {period_start}
period_end: {period_end}
type: ceo_briefing
status: {status_text.lower().replace(' ', '_')}
revenue: {revenue}
expenses: {expenses}
net_profit: {net_profit}
tasks_completed: {tasks_completed}
---

# Monday Morning Briefing

**Week of {period_start} to {period_end}**

**Overall Status:** {status_emoji} {status_text}

---

## Executive Summary

| Metric | This Week | Status |
|--------|-----------|--------|
| **Revenue** | ${revenue:,.2f} | {"📈" if revenue > 0 else "📉"} |
| **Expenses** | ${expenses:,.2f} | {"⚠️" if revenue > 0 and expenses > revenue * 0.7 else "✅"} |
| **Net Profit** | ${net_profit:,.2f} | {"✅" if net_profit > 0 else "🔴" if net_profit < 0 else "➖"} |
| **Tasks Completed** | {tasks_completed} | {"✅" if tasks_completed > 0 else "➖"} |

---

## 1. Financial Performance

### Revenue & Expenses

| Category | Amount |
|----------|--------|
| Revenue | ${revenue:,.2f} |
| Expenses | ${expenses:,.2f} |
| Net Profit/Loss | ${net_profit:,.2f} |

**Profit Margin:** {(net_profit/revenue*100) if revenue > 0 else 0:.1f}%

---

## 2. Tasks Completed

**Total:** {tasks_completed} tasks processed this week

"""

    # Task breakdown by source
    if tasks.get('by_source'):
        briefing += "### By Source\n"
        for source, count in sorted(tasks['by_source'].items(), key=lambda x: x[1], reverse=True):
            briefing += f"- **{source.replace('_', ' ').title()}:** {count}\n"
        briefing += "\n"

    # Task breakdown by type
    if tasks.get('by_type'):
        briefing += "### By Type\n"
        for task_type, count in sorted(tasks['by_type'].items(), key=lambda x: x[1], reverse=True):
            briefing += f"- **{task_type.replace('_', ' ').title()}:** {count}\n"
        briefing += "\n"

    # Task breakdown by priority
    if tasks.get('by_priority'):
        briefing += "### By Priority\n"
        priority_order = ['critical', 'high', 'medium', 'low']
        priority_emojis = {'critical': '🔴', 'high': '🟠', 'medium': '🟡', 'low': '🟢'}
        for priority in priority_order:
            count = tasks['by_priority'].get(priority, 0)
            if count > 0:
                emoji = priority_emojis.get(priority, '')
                briefing += f"- {emoji} **{priority.title()}:** {count}\n"
        briefing += "\n"

    # Top completed tasks
    if tasks.get('tasks'):
        briefing += "### Top Completed Tasks\n"
        # Sort by modification time (most recent first)
        sorted_tasks = sorted(tasks['tasks'], key=lambda x: x['mod_time'], reverse=True)
        for i, task in enumerate(sorted_tasks[:5]):  # Show top 5
            briefing += f"- **{task['title']}** ({task['source']})\n"
        briefing += "\n"

    # Recommendations
    briefing += """---

## 3. Recommendations

Based on this week's performance:

"""

    if net_profit < 0:
        briefing += "- **Financial:** Immediate attention needed on cost reduction or revenue generation.\n"
    elif net_profit > 0 and expenses > revenue * 0.7:
        briefing += "- **Financial:** Consider cost optimization as expenses are high relative to revenue.\n"
    else:
        briefing += "- **Financial:** Maintain current strategy, profitability is healthy.\n"

    if tasks_completed == 0:
        briefing += "- **Operations:** Investigate why no tasks were completed this week.\n"
    elif tasks_completed < 5:
        briefing += "- **Operations:** Consider increasing task throughput.\n"
    else:
        briefing += "- **Operations:** Good task completion rate this week.\n"

    briefing += f"""

## 4. Looking Ahead

- Monitor cash flow based on current revenue trends
- Review task priorities for next week
- Follow up on any pending approvals

---
*Auto-generated by CEO Briefing Generator on {today}*
"""

    return briefing


def main():
    """Main entry point."""
    print("Generating CEO Monday Morning Briefing...")
    
    # Get the date range for the past 7 days
    end_date = datetime.now()
    start_date = end_date - timedelta(days=7)
    period_start = start_date.strftime('%Y-%m-%d')
    period_end = end_date.strftime('%Y-%m-%d')
    
    # Analyze accounting data
    print("Analyzing accounting data...")
    accounting_data = parse_accounting_data()
    
    # Analyze completed tasks
    print("Analyzing completed tasks...")
    tasks_data = analyze_completed_tasks(days_back=7)
    
    # Generate briefing
    print("Generating briefing...")
    briefing_content = generate_monday_briefing(
        accounting_data, 
        tasks_data, 
        period_start, 
        period_end
    )
    
    # Write to file
    briefing_filename = f"Monday_Morning_Briefing_{period_end}.md"
    briefing_path = BRIEFINGS_DIR / briefing_filename
    
    with open(briefing_path, 'w', encoding='utf-8') as f:
        f.write(briefing_content)
    
    print(f"CEO Monday Morning Briefing generated successfully: {briefing_path}")
    print(f"Period: {period_start} to {period_end}")
    print(f"Tasks completed: {tasks_data.get('total_completed', 0)}")
    print(f"Revenue: ${accounting_data.get('revenue', 0):,.2f}")
    print(f"Expenses: ${accounting_data.get('expenses', 0):,.2f}")
    print(f"Net Profit: ${(accounting_data.get('revenue', 0) - accounting_data.get('expenses', 0)):,.2f}")


if __name__ == "__main__":
    main()