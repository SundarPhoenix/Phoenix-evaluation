import json
import sqlite3
from pathlib import Path
from datetime import datetime

DB = Path(__file__).resolve().parent.parent / 'data' / 'phoenix.db'

def conn():
    DB.parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(DB)

def init_db():
    c = conn()
    c.execute('CREATE TABLE IF NOT EXISTS audit_events (id INTEGER PRIMARY KEY AUTOINCREMENT,event_type TEXT,detail TEXT,created_at TEXT DEFAULT CURRENT_TIMESTAMP)')
    c.execute('CREATE TABLE IF NOT EXISTS app_state (state_key TEXT PRIMARY KEY, state_json TEXT NOT NULL, updated_at TEXT NOT NULL)')
    c.execute('CREATE TABLE IF NOT EXISTS task_notifications (id INTEGER PRIMARY KEY AUTOINCREMENT, task_key TEXT NOT NULL, assignee TEXT NOT NULL, role TEXT NOT NULL, title TEXT NOT NULL, status TEXT NOT NULL, updated_at TEXT NOT NULL)')
    c.commit(); c.close()

def load_app_state():
    c = conn()
    row = c.execute("SELECT state_json FROM app_state WHERE state_key='local_workspace'").fetchone()
    c.close()
    if not row:
        return {}
    try:
        return json.loads(row[0])
    except (TypeError, json.JSONDecodeError):
        return {}

def _safe(value):
    """JSON-safe state; uploaded document bytes are intentionally never persisted."""
    if isinstance(value, dict):
        return {str(k): _safe(v) for k, v in value.items() if k not in {'content','pdf_bytes','baseline_pdf_bytes','annotated_brief_bytes'}}
    if isinstance(value, list):
        return [_safe(v) for v in value]
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    return str(value)

def save_app_state(state):
    payload = json.dumps(_safe(state), ensure_ascii=False)
    c = conn()
    c.execute("INSERT INTO app_state(state_key,state_json,updated_at) VALUES ('local_workspace',?,?) ON CONFLICT(state_key) DO UPDATE SET state_json=excluded.state_json, updated_at=excluded.updated_at", (payload, datetime.now().isoformat(timespec='seconds')))
    c.commit(); c.close()

def save_task_snapshot(tasks):
    """Persist a local task snapshot for continuity; not an access-control boundary."""
    now = datetime.now().isoformat(timespec='seconds')
    c = conn()
    c.execute('DELETE FROM task_notifications')
    for task in tasks:
        c.execute('INSERT INTO task_notifications(task_key,assignee,role,title,status,updated_at) VALUES (?,?,?,?,?,?)', (str(task.get('task_id','')), str(task.get('assigned_to','')), str(task.get('role','')), str(task.get('task','')), str(task.get('status','')), now))
    c.commit(); c.close()

def get_task_snapshot():
    c = conn()
    rows = c.execute('SELECT task_key,assignee,role,title,status,updated_at FROM task_notifications ORDER BY id').fetchall()
    c.close()
    return [{'task_id':r[0], 'assigned_to':r[1], 'role':r[2], 'task':r[3], 'status':r[4], 'updated_at':r[5]} for r in rows]
