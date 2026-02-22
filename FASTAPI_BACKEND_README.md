# Headless FastAPI Backend for AI Employee

This is a headless FastAPI backend that replaces the previous Flask/ChatKit interface. It provides API endpoints for the Next.js frontend to interact with the AI employee system.

## Features

1. **Data Access (The Vault)**:
   - Endpoint: `GET /api/vault/list` - Returns JSON with filename, category, and timestamp for files in Needs_Action, Approved, In_Progress, and Done folders.

2. **Workflow Actions**:
   - Endpoint: `POST /api/vault/move` - Takes filename and target_folder as input and moves the file using shutil. This powers the "Approve" and "Done" buttons in Next.js.

3. **Odoo Integration**:
   - Endpoint: `GET /api/odoo/summary` - Connects to Odoo and returns total unpaid invoices count, recent customer activities, and any pending Odoo tasks for the AI employee.

4. **System Monitoring**:
   - Endpoint: `GET /api/system/health` - Returns CPU usage, RAM, and whether the main AI agent script is running.

5. **Connectivity & Security (CORS)**:
   - CORSMiddleware enabled to allow http://localhost:3000 so the Next.js frontend can communicate with this FastAPI server.

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Make sure your `.env` file contains the necessary Odoo credentials:
```
ODOO_URL=https://your-odoo-instance.odoo.com
ODOO_DB=your-database-name
ODOO_USERNAME=your-username
ODOO_PASSWORD=your-password
```

3. Run the server:
```bash
python start_server.py
```

The server will start on `http://127.0.0.1:8000`

## API Endpoints

### GET `/api/vault/list`
Returns a list of all files in the watched vault folders (Needs_Action, Approved, In_Progress, Done) with their metadata.

### POST `/api/vault/move`
Moves a file from its current location to a target folder.
- Query parameters:
  - `filename`: Name of the file to move
  - `target_folder`: Target folder (Needs_Action, Approved, In_Progress, Done)

### GET `/api/odoo/summary`
Returns Odoo integration data including:
- Total unpaid invoices count
- Recent customer activities
- Pending Odoo tasks for the AI employee

### GET `/api/system/health`
Returns system health metrics:
- CPU usage percentage
- RAM usage percentage and totals
- Status of the main AI agent script
- Timestamp

### GET `/`
Root endpoint confirming the API is running.

## Technical Specifications

- Uses FastAPI lifespan for startup/shutdown
- Enables CORSMiddleware for Next.js frontend communication
- Runs on host="127.0.0.1" and port=8000
- Handles NoneType errors for psutil cmdline
- Removes all HTML, Jinja2, and ChatKit-related code