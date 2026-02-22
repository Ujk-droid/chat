# Full-Time Employee Mode

This mode activates a comprehensive business automation system with four key capabilities:

## Features

### 1. Odoo to Social Media
- Fetches latest products from Odoo ERP
- Generates 3 creative LinkedIn posts per product using OpenAI
- Saves posts to `vault/Needs_Action/Social/` for review

### 2. Financial Audit
- Scans unpaid invoices from Odoo
- Identifies risk clients and generates AI-powered risk summary
- Updates `Dashboard.md` with financial information

### 3. Autonomous Loop
- Monitors `vault/Approved/` for approved content
- Automatically posts approved content to social media
- Moves processed files to `vault/Done/`

### 4. CEO Alert
- Checks for invoices overdue by more than 30 days
- Sends WhatsApp alerts via Twilio to CEO
- Provides immediate notification of critical payment issues

## Usage

### Single Run
```bash
python full_time_employee_mode.py
```

### Continuous Mode
```bash
python full_time_employee_mode.py --continuous --interval 60
```
This runs the full suite of tasks every 60 minutes.

## Prerequisites

- OpenAI API key in `.env` file
- Odoo credentials in `.env` file
- (For CEO Alerts) Twilio credentials in `.env` file

## Skills Architecture

The system is built with modular skills in the `skills/` directory:

- `skills/odoo_social_media.py` - Product-to-social-media generation
- `skills/financial_audit.py` - Risk assessment and dashboard updates
- `skills/autonomous_loop.py` - Approved content posting
- `skills/ceo_alert.py` - Overdue invoice alerts

## Output Locations

- LinkedIn posts: `vault/Needs_Action/Social/`
- Financial data: `Dashboard.md`
- Processed content: `vault/Done/`
- Pending actions: `vault/Needs_Action/`