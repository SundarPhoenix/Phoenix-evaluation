"""Phoenix clean-room demonstration workflow engine; SQLite, synthetic data only."""
import sqlite3, json, hashlib, secrets
from pathlib import Path
from datetime import datetime, timezone

STAGES=('AGENCY','PM_QC','REVIEW','PM_REVIEW_GATE','FORMAL','QA','PM_RELEASE','RELEASED')
ROLES={'pm':'PM','agency':'Agency','market':'Marketing','tech':'Technical','qa':'QA'}
def users():
    return {f'{prefix}{n}':{'role':role} for prefix,role in ROLES.items() for n in range(1,4)}
def now(): return datetime.now(timezone.utc).isoformat(timespec='seconds')
def connect(path):
    conn=sqlite3.connect(path,check_same_thread=False); conn.row_factory=sqlite3.Row; conn.execute('PRAGMA foreign_keys=ON'); return conn
def init(conn):
    conn.executescript('''
    CREATE TABLE IF NOT EXISTS cr(id INTEGER PRIMARY KEY, title TEXT NOT NULL, pm TEXT NOT NULL, agency TEXT NOT NULL, marketing TEXT NOT NULL, technical TEXT NOT NULL, qa TEXT NOT NULL, created TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS co(id INTEGER PRIMARY KEY, cr_id INTEGER NOT NULL REFERENCES cr(id), component TEXT NOT NULL, stage TEXT NOT NULL DEFAULT 'AGENCY', proof_version INTEGER NOT NULL DEFAULT 0, qc_pass INTEGER NOT NULL DEFAULT 0, review_gate INTEGER NOT NULL DEFAULT 0, UNIQUE(cr_id,component));
    CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY, cr_id INTEGER NOT NULL REFERENCES cr(id), co_id INTEGER NOT NULL REFERENCES co(id), stage TEXT NOT NULL, actor TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending', created TEXT NOT NULL, claimed TEXT, completed TEXT);
    CREATE TABLE IF NOT EXISTS decisions(id INTEGER PRIMARY KEY, co_id INTEGER NOT NULL REFERENCES co(id), proof_version INTEGER NOT NULL, stage TEXT NOT NULL, actor TEXT NOT NULL, decision TEXT NOT NULL, note TEXT, created TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS documents(id INTEGER PRIMARY KEY, co_id INTEGER NOT NULL REFERENCES co(id), proof_version INTEGER NOT NULL, kind TEXT NOT NULL, filename TEXT NOT NULL, data BLOB NOT NULL, sha256 TEXT NOT NULL, uploaded_by TEXT NOT NULL, created TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS cr_mde(cr_id INTEGER PRIMARY KEY REFERENCES cr(id), brand TEXT, market TEXT, change_type TEXT, languages TEXT, impact_json TEXT, proposals_json TEXT, decision_notes TEXT, created TEXT);
    CREATE TABLE IF NOT EXISTS notifications(id INTEGER PRIMARY KEY, cr_id INTEGER NOT NULL, co_id INTEGER, recipient TEXT NOT NULL, message TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'unread', created TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS cr_communications(id INTEGER PRIMARY KEY, cr_id INTEGER NOT NULL REFERENCES cr(id), category TEXT NOT NULL, subject TEXT NOT NULL, message TEXT NOT NULL, filename TEXT, data BLOB, sha256 TEXT, uploaded_by TEXT NOT NULL, created TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY, cr_id INTEGER NOT NULL, co_id INTEGER, actor TEXT NOT NULL, event TEXT NOT NULL, detail TEXT, created TEXT NOT NULL);
    '''); conn.commit()
def log(conn,cr,co,actor,event,detail=''):
    conn.execute('INSERT INTO audit(cr_id,co_id,actor,event,detail,created) VALUES(?,?,?,?,?,?)',(cr,co,actor,event,detail,now()))
def task(conn,cr,co,stage,actor):
    conn.execute('INSERT INTO tasks(cr_id,co_id,stage,actor,created) VALUES(?,?,?,?,?)',(cr,co,stage,actor,now()))
    conn.execute('INSERT INTO notifications(cr_id,co_id,recipient,message,created) VALUES(?,?,?,?,?)',(cr,co,actor,f'CR-PHX-{cr:04d} / CO-{co:04d}: {stage.replace("_"," " )} task assigned. Open My Inbox.',now()))
def cr_info(conn,cr): return conn.execute('SELECT * FROM cr WHERE id=?',(cr,)).fetchone()
def co_info(conn,co): return conn.execute('SELECT * FROM co WHERE id=?',(co,)).fetchone()
def owners(info,stage):
    return {'AGENCY':[info['agency']],'PM_QC':[info['pm']],'REVIEW':[info['marketing'],info['technical']], 'PM_REVIEW_GATE':[info['pm']], 'FORMAL':[info['marketing'],info['technical']], 'QA':[info['qa']], 'PM_RELEASE':[info['pm']]}.get(stage,[])
def create(conn,title,pm,agency,marketing,technical,qa,components,briefs=None):
    u=users(); names=[pm,agency,marketing,technical,qa]
    if any(x not in u for x in names) or [u[x]['role'] for x in names]!=['PM','Agency','Marketing','Technical','QA']: raise ValueError('Invalid role assignment')
    if not components or len(set(components))!=len(components): raise ValueError('Select distinct components')
    if briefs is not None and set(briefs)!=set(components): raise ValueError('Every selected CO requires its own annotated brief')
    with conn:
        cur=conn.execute('INSERT INTO cr(title,pm,agency,marketing,technical,qa,created) VALUES(?,?,?,?,?,?,?)',(title,pm,agency,marketing,technical,qa,now())); cr=cur.lastrowid
        for component in components:
            co=conn.execute('INSERT INTO co(cr_id,component,stage) VALUES(?,?,?)',(cr,component,'AGENCY')).lastrowid
            if briefs and component in briefs:
                filename,data=briefs[component]; save_doc(conn,co,0,'BRIEF',filename,data,pm)
            task(conn,cr,co,'AGENCY',agency)
            log(conn,cr,co,pm,'CO_CREATED',component)
        log(conn,cr,None,pm,'CR_CREATED',title)
    return cr
def save_doc(conn,co,version,kind,filename,data,actor):
    if not data or len(data)>25_000_000: raise ValueError('Document must be 1 byte to 25 MB')
    if not data.startswith(b'%PDF-'): raise ValueError('Only PDF files supported in this demo')
    if kind not in ('BRIEF','PROOF','CORRECTION','SOURCE'): raise ValueError('Invalid document type')
    digest=hashlib.sha256(data).hexdigest()
    return conn.execute('INSERT INTO documents(co_id,proof_version,kind,filename,data,sha256,uploaded_by,created) VALUES(?,?,?,?,?,?,?,?)',(co,version,kind,Path(filename).name,data,digest,actor,now())).lastrowid
def active_task(conn,co,stage,actor):
    return conn.execute("SELECT * FROM tasks WHERE co_id=? AND stage=? AND actor=? AND status IN ('pending','claimed') ORDER BY id DESC LIMIT 1",(co,stage,actor)).fetchone()
def claim(conn,co,actor):
    c=co_info(conn,co)
    if not c: raise ValueError('Unknown CO')
    cr=cr_info(conn,c['cr_id']); stage=c['stage']
    if actor not in owners(cr,stage): raise PermissionError('Not the assigned owner')
    with conn:
        t=active_task(conn,co,stage,actor)
        if not t: raise ValueError('No active task')
        if t['status']=='pending': conn.execute("UPDATE tasks SET status='claimed',claimed=? WHERE id=?",(now(),t['id']))
        log(conn,c['cr_id'],co,actor,'TASK_CLAIMED',stage)
def require(conn,co,actor,stage):
    c=co_info(conn,co)
    if not c or c['stage']!=stage: raise ValueError('Incorrect workflow stage')
    cr=cr_info(conn,c['cr_id'])
    if actor not in owners(cr,stage): raise PermissionError('Wrong assigned account')
    t=active_task(conn,co,stage,actor)
    if not t or t['status']!='claimed': raise PermissionError('Claim your own current-stage task first')
    return c,cr,t
def finish(conn,t): conn.execute("UPDATE tasks SET status='completed',completed=? WHERE id=?",(now(),t['id']))
def transition(conn,c,stage):
    conn.execute('UPDATE co SET stage=? WHERE id=?',(stage,c['id']))
    cr=cr_info(conn,c['cr_id'])
    for actor in owners(cr,stage): task(conn,c['cr_id'],c['id'],stage,actor)
def decision(conn,c,stage,actor,result,note):
    conn.execute('INSERT INTO decisions(co_id,proof_version,stage,actor,decision,note,created) VALUES(?,?,?,?,?,?,?)',(c['id'],c['proof_version'],stage,actor,result,note,now()))
    log(conn,c['cr_id'],c['id'],actor,stage+'_'+result,note)
def submit_proof(conn,co,actor,filename,data):
    c,cr,t=require(conn,co,actor,'AGENCY')
    with conn:
        version=c['proof_version']+1
        save_doc(conn,co,version,'PROOF',filename,data,actor)
        conn.execute('UPDATE co SET proof_version=?,qc_pass=0,review_gate=0 WHERE id=?',(version,co))
        finish(conn,t); transition(conn,c,'PM_QC'); log(conn,c['cr_id'],co,actor,'PROOF_SUBMITTED',f'P{version}')
def act(conn,co,actor,result,note='',correction=None):
    c=co_info(conn,co)
    if not c: raise ValueError('Unknown CO')
    stage=c['stage']
    if stage=='AGENCY': raise ValueError('Agency must submit proof')
    if stage=='RELEASED': raise ValueError('Already released')
    if result not in ('approve','reject'): raise ValueError('Invalid decision')
    if result=='reject' and not note.strip(): raise ValueError('Rejection requires a reason')
    c,cr,t=require(conn,co,actor,stage)
    with conn:
        if correction:
            filename,data=correction
            save_doc(conn,co,c['proof_version'],'CORRECTION',filename,data,actor)
        decision(conn,c,stage,actor,result,note)
        finish(conn,t)
        if result=='reject':
            # Invalidate outstanding parallel reviewer tasks; history retained.
            conn.execute("UPDATE tasks SET status='cancelled',completed=? WHERE co_id=? AND stage=? AND status IN ('pending','claimed')",(now(),co,stage))
            transition(conn,c,'AGENCY'); log(conn,c['cr_id'],co,actor,'RETURNED_TO_AGENCY',stage)
            return
        if stage in ('REVIEW','FORMAL'):
            # Both independent actors must approve the exact same proof version.
            needed=set(owners(cr,stage))
            approved={r['actor'] for r in conn.execute("SELECT actor FROM decisions WHERE co_id=? AND stage=? AND proof_version=? AND decision='approve'",(co,stage,c['proof_version']))}
            if not needed.issubset(approved): return
        if stage=='PM_QC':
            if not conn.execute("SELECT 1 FROM documents WHERE co_id=? AND kind='BRIEF' LIMIT 1",(co,)).fetchone(): raise ValueError('Upload PM annotated brief to repository before QC approval')
            conn.execute('UPDATE co SET qc_pass=1 WHERE id=?',(co,))
            transition(conn,c,'REVIEW')
        elif stage=='REVIEW': transition(conn,c,'PM_REVIEW_GATE')
        elif stage=='PM_REVIEW_GATE':
            if not c['qc_pass']: raise ValueError('QC must pass')
            transition(conn,c,'FORMAL')
        elif stage=='FORMAL': transition(conn,c,'QA')
        elif stage=='QA': transition(conn,c,'PM_RELEASE')
        elif stage=='PM_RELEASE':
            conn.execute("UPDATE co SET stage='RELEASED' WHERE id=?",(co,)); log(conn,c['cr_id'],co,actor,'FINAL_RELEASE','')
        else: raise ValueError('Unexpected stage')
def inbox(conn,actor):
    return conn.execute("SELECT t.*,c.component,c.proof_version,c.stage AS live_stage,r.title FROM tasks t JOIN co c ON c.id=t.co_id JOIN cr r ON r.id=t.cr_id WHERE t.actor=? AND t.status IN ('pending','claimed') AND t.stage=c.stage ORDER BY t.created,t.id",(actor,)).fetchall()
def documents(conn,co): return conn.execute('SELECT id,co_id,proof_version,kind,filename,sha256,uploaded_by,created FROM documents WHERE co_id=? ORDER BY id',(co,)).fetchall()
def get_document(conn,doc_id):
    d=conn.execute('SELECT * FROM documents WHERE id=?',(doc_id,)).fetchone()
    if not d: raise ValueError('Document not found')
    if hashlib.sha256(d['data']).hexdigest()!=d['sha256']: raise ValueError('Document integrity check failed')
    return d


def save_mde(conn,cr_id,actor,brand,market,change,languages,impact,proposals,notes):
    with conn:
        conn.execute('INSERT INTO cr_mde(cr_id,brand,market,change_type,languages,impact_json,proposals_json,decision_notes,created) VALUES(?,?,?,?,?,?,?,?,?)',
                     (cr_id,brand,market,change,json.dumps(languages),json.dumps(impact),json.dumps(proposals),notes,now()))
        log(conn,cr_id,None,actor,'MDE_PM_CONFIRMED',f'{brand} | {market} | {change}; {notes}')

def mde_info(conn,cr_id):
    return conn.execute('SELECT * FROM cr_mde WHERE cr_id=?',(cr_id,)).fetchone()

def notifications(conn,actor):
    return conn.execute('SELECT * FROM notifications WHERE recipient=? ORDER BY id DESC LIMIT 100',(actor,)).fetchall()

def mark_notification_read(conn,notification_id,actor):
    with conn:
        conn.execute("UPDATE notifications SET status='read' WHERE id=? AND recipient=?",(notification_id,actor))


def add_cr_communication(conn, cr_id, actor, category, subject, message, attachment=None):
    """Retain a CR-level communication and optional PDF, without changing CO proof versions."""
    cr=cr_info(conn,cr_id)
    if not cr: raise ValueError('Unknown change request')
    if actor not in (cr['pm'],cr['agency'],cr['marketing'],cr['technical'],cr['qa']):
        raise PermissionError('Only assigned stakeholders may add communications')
    allowed=('Requester instruction','Scope change','Clarification','Omitted change','Meeting notes','Other')
    if category not in allowed: raise ValueError('Select a valid communication category')
    if not subject.strip() or not message.strip(): raise ValueError('Subject and communication details are required')
    filename=data=digest=None
    if attachment:
        filename, data=attachment
        if not data.startswith(b'%PDF-') or len(data)>25_000_000: raise ValueError('Attach a PDF up to 25 MB')
        filename=Path(filename).name
        digest=hashlib.sha256(data).hexdigest()
    with conn:
        cur=conn.execute('INSERT INTO cr_communications(cr_id,category,subject,message,filename,data,sha256,uploaded_by,created) VALUES(?,?,?,?,?,?,?,?,?)',
            (cr_id,category,subject.strip(),message.strip(),filename,data,digest,actor,now()))
        log(conn,cr_id,None,actor,'CR_COMMUNICATION_ADDED',f'{category}: {subject.strip()}')
    return cur.lastrowid

def cr_communications(conn,cr_id):
    return conn.execute('SELECT id,cr_id,category,subject,message,filename,uploaded_by,created FROM cr_communications WHERE cr_id=? ORDER BY id DESC',(cr_id,)).fetchall()

def get_cr_communication_attachment(conn,communication_id):
    row=conn.execute('SELECT filename,data,sha256 FROM cr_communications WHERE id=?',(communication_id,)).fetchone()
    if not row or row['data'] is None: raise ValueError('Attachment unavailable')
    if hashlib.sha256(row['data']).hexdigest()!=row['sha256']: raise ValueError('Attachment integrity check failed')
    return row

def search_change_records(conn,query):
    """Search CR ID/title and CO ID/component; numeric fragments match formatted IDs."""
    q=query.strip().lower()
    rows=conn.execute('SELECT c.id AS co_id,c.cr_id,c.component,c.stage,c.proof_version,r.title,r.pm,r.agency FROM co c JOIN cr r ON r.id=c.cr_id ORDER BY c.cr_id DESC,c.id').fetchall()
    if not q: return rows
    return [r for r in rows if any(q in item for item in (f'cr-phx-{r["cr_id"]:04d}',f'co-{r["co_id"]:04d}',r['title'].lower(),r['component'].lower(),str(r['cr_id']),str(r['co_id'])))]

def shared_component_conflicts(conn,cr_id):
    """Potential overlaps only: same component and, when known, same brand/market."""
    current=conn.execute('SELECT brand,market FROM cr_mde WHERE cr_id=?',(cr_id,)).fetchone()
    own=conn.execute('SELECT component FROM co WHERE cr_id=?',(cr_id,)).fetchall()
    found=[]
    for row in own:
        other=conn.execute("""SELECT c.id AS co_id,c.cr_id,c.component,c.stage,r.title,m.brand,m.market
            FROM co c JOIN cr r ON r.id=c.cr_id LEFT JOIN cr_mde m ON m.cr_id=c.cr_id
            WHERE c.cr_id<>? AND lower(c.component)=lower(?) AND c.stage<>'RELEASED' ORDER BY c.cr_id""",(cr_id,row['component'])).fetchall()
        for o in other:
            same_scope=bool(current and current['brand'] and current['market'] and o['brand']==current['brand'] and o['market']==current['market'])
            found.append({'Component':o['component'],'Other CR':f'CR-PHX-{o["cr_id"]:04d}','Other CO':f'CO-{o["co_id"]:04d}','Stage':o['stage'],'Brand/market match': 'Yes' if same_scope else 'Unverified / different','Other CR title':o['title']})
    return found
