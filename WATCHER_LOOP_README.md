# Senior Executive Assistant Agent (Digital FTE) - The Watcher Loop

This system continuously monitors the `Needs_Action/` folder for new .md files and processes them according to the defined workflow.

## How It Works

1. **Monitoring**: The system checks the `Vault_Template/Needs_Action` folder every 2 minutes
2. **Priority Detection**: If a file has `priority: high`, it triggers special processing
3. **Content Analysis**: Compares content with `Company_Handbook.md`
4. **Action Based on Content**:
   - **Routine Queries** (e.g., "Who are you?", "Office hours?"): Sends an immediate reply via Gmail MCP
   - **Payments/Meetings**: Creates a detailed draft in `Pending_Approval/` and alerts the user
   - **Other High Priority**: Creates a general draft in `Pending_Approval/` and alerts the user

## Files Created

- `watcher_loop.py`: Main monitoring and processing script
- `run_digital_fte.py`: Startup script to run the watcher loop
- `Logs/actions.json`: Records all actions taken by the system
- `Vault_Template/Pending_Approval/`: Directory for drafts requiring approval
- `Vault_Template/Done/`: Directory for processed files

## Alerts

- System plays a beep and prints a large ASCII "!! ALERT !!" banner when urgent action is needed
- Error reports are created as `ERROR_REPORT.md` if any issues occur

## Dependencies

- Python 3.x
- Gmail API credentials (`credentials.json` and `token.pickle`)
- Required packages listed in `requirements.txt`

## Running the System

To start the watcher loop:

```bash
python run_digital_fte.py
```

Or on Windows:

```cmd
python run_digital_fte.py
```

The system will run continuously until stopped with Ctrl+C.

## Logging

All actions are logged to `logs/actions.json` with the following information:
- Timestamp
- Email ID
- Action taken
- Reasoning summary
- Status