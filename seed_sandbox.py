from pathlib import Path
from engine import connect,init,create,save_doc,log

def pdf(text):
    stream=f'BT /F1 15 Tf 50 740 Td ({text}) Tj ET'.encode('ascii')
    objects=[b'<< /Type /Catalog /Pages 2 0 R >>',b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>',b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>',b'<< /Length '+str(len(stream)).encode()+b' >>\nstream\n'+stream+b'\nendstream']
    out=b'%PDF-1.4\n'; offsets=[0]
    for i,obj in enumerate(objects,1):
        offsets.append(len(out));out+=f'{i} 0 obj\n'.encode()+obj+b'\nendobj\n'
    xref=len(out);out+=f'xref\n0 {len(offsets)}\n0000000000 65535 f \n'.encode()
    for off in offsets[1:]:out+=f'{off:010d} 00000 n \n'.encode()
    out+=f'trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF'.encode()
    return out

if __name__=='__main__':
    path=Path(__file__).resolve().parent/'data'/'phoenix_sandbox.sqlite3';path.parent.mkdir(exist_ok=True)
    conn=connect(path);init(conn)
    if not conn.execute('SELECT 1 FROM cr LIMIT 1').fetchone():
        cr=create(conn,'DEMO ONLY - fictional carton and tube update','pm1','agency1','market3','tech1','qa1',['Carton','Tube'])
        for co in conn.execute('SELECT id,component FROM co WHERE cr_id=?',(cr,)).fetchall():
            with conn:
                save_doc(conn,co['id'],0,'BRIEF',f'{co["component"]}_Annotated_Brief.pdf',pdf(f'FICTIONAL {co["component"].upper()} BRIEF - NO REAL CLIENT DATA'),'pm1')
                log(conn,cr,co['id'],'pm1','DEMO_BRIEF_ADDED','Synthetic document')
        print('Seeded fictional CR-PHX-%04d'%cr)
    else: print('Sandbox already has data; existing records preserved')
