from engine import connect,init,create
from seed_sandbox import pdf
from io import BytesIO

def new_session():
    conn=connect(':memory:'); init(conn)
    create(conn,'Synthetic carton and tube change','pm1','agency1','market1','tech1','qa1',['Carton','Tube'],briefs={c:(c+'_brief.pdf',pdf('FICTIONAL '+c+' - requested text: SAMPLE 20 mg')) for c in ['Carton','Tube']})
    return conn

class Sample(BytesIO):
    def __init__(self,name,data):
        super().__init__(data); self.name=name

def sample_document(st,label,**kwargs):
    key=kwargs.get('key',label)
    choice=st.selectbox(label,['None','Synthetic brief: SAMPLE 20 mg','Synthetic proof: SAMPLE 10 mg','Synthetic proof: SAMPLE 20 mg'],key=key)
    if choice=='None': return None
    return Sample('synthetic_'+('brief' if 'brief' in choice else 'proof')+'.pdf',pdf(choice))
