"""Advisory, deterministic text comparison for synthetic artwork PDFs.
Not a pixel diff, annotation detection guarantee, or validated proofreading system.
"""
import difflib
import re
from collections import Counter

def extract_pages(pdf_bytes):
    import fitz
    doc=fitz.open(stream=pdf_bytes,filetype='pdf')
    pages=[]
    for page in doc:
        text=page.get_text('text',sort=True)
        annotations=[]
        annot=page.first_annot
        while annot:
            annotations.append({'type':str(annot.type[1]),'content':(annot.info or {}).get('content','')})
            annot=annot.next
        pages.append({'text':text,'annotations':annotations})
    doc.close()
    return pages

def compare_pdfs(brief_bytes,proof_bytes):
    left=extract_pages(brief_bytes);right=extract_pages(proof_bytes)
    def norm(s): return re.sub(r'\s+',' ',s).strip()
    a=norm(' '.join(p['text'] for p in left));b=norm(' '.join(p['text'] for p in right))
    # SequenceMatcher is useful for indicative changes, not compliance judgments.
    diff=list(difflib.ndiff(a.split(),b.split()))
    removed=[x[2:] for x in diff if x.startswith('- ')]
    added=[x[2:] for x in diff if x.startswith('+ ')]
    return {'brief_pages':len(left),'proof_pages':len(right),'brief_annotations':sum(len(p['annotations']) for p in left),
            'proof_annotations':sum(len(p['annotations']) for p in right),
            'brief_text_chars':len(a),'proof_text_chars':len(b),
            'similarity_percent':round(difflib.SequenceMatcher(None,a,b,autojunk=False).ratio()*100,1) if a or b else None,
            'removed':removed[:80],'added':added[:80],
            'brief_annotation_details':[(i+1,x['type'],x['content'][:200]) for i,p in enumerate(left) for x in p['annotations']][:30],
            'limitations':'Text extraction cannot reliably detect rasterised/scanned changes, artwork positioning, colours, font appearance, or all flattened annotations. A matching score does not mean approval.'}
