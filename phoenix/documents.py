"""Local immutable demo document store. Not GxP validated or cloud durable."""
from pathlib import Path
from datetime import datetime, timezone
from hashlib import sha256
import json, os, tempfile, uuid

ROOT = Path(__file__).resolve().parent.parent / "data" / "documents"

def save_document(data, filename, cr_id, co_id=None, category="supporting", actor="Demo user", source_document_id=None):
    if not isinstance(data, bytes) or not data:
        raise ValueError("A nonempty document is required")
    if len(data) > 25 * 1024 * 1024:
        raise ValueError("Demo file limit is 25 MB")
    if not cr_id or '/' in cr_id or '\\' in cr_id:
        raise ValueError("Invalid CR")
    digest = sha256(data).hexdigest()
    doc_id = str(uuid.uuid4())
    folder = ROOT / cr_id
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / (doc_id + ".bin")
    # Exclusive creation: an existing document can never be overwritten.
    with path.open('xb') as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    meta = {"document_id":doc_id,"cr_id":cr_id,"co_id":co_id,"category":category,
            "filename":Path(filename).name,"sha256":digest,"size_bytes":len(data),
            "actor":actor,"created_at":datetime.now(timezone.utc).isoformat(),
            "source_document_id":source_document_id}
    with (folder / (doc_id + ".json")).open('x',encoding='utf-8') as f:
        json.dump(meta,f,indent=2)
    return meta

def read_document(cr_id, document_id):
    if not cr_id or not document_id or '/' in cr_id or '/' in document_id or '\\' in cr_id or '\\' in document_id:
        raise ValueError("Invalid document reference")
    folder = ROOT / cr_id
    meta = json.loads((folder / (document_id + ".json")).read_text(encoding='utf-8'))
    data = (folder / (document_id + ".bin")).read_bytes()
    if sha256(data).hexdigest() != meta['sha256']:
        raise ValueError("Stored document checksum mismatch")
    return data

def list_documents(cr_id, co_id=None):
    if not cr_id or '/' in cr_id or '\\' in cr_id:
        return []
    folder = ROOT / cr_id
    if not folder.exists():
        return []
    items = []
    for path in folder.glob('*.json'):
        try:
            item=json.loads(path.read_text(encoding='utf-8'))
            if co_id is None or item.get('co_id') in (None, co_id):
                items.append(item)
        except (ValueError, OSError):
            continue
    return sorted(items,key=lambda x:x['created_at'])
