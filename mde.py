"""Original Phoenix v7 impact and mapping rules, adapted for v8.1 demo accounts.
These are deterministic illustrative rules, NOT trained AI or validated regulatory logic.
"""
import re
from phoenix.engine import load_master_data, impact_assessment, resolve_assignments

COMPONENT_EXTRAS=['Foil','Sachet','Bottle','Closure','Sleeve','Pouch','Vial Label','Ship Case','Insert','Blister','Label','Leaflet','Carton','Tube']

def master(): return load_master_data()
def choices(md,key,col):
    return [str(v) for v in md[key][col].tolist() if str(v).strip()]
def all_components(md): return list(dict.fromkeys(choices(md,'Components','component')+COMPONENT_EXTRAS))
def to_demo_user(raw,role):
    """Translate legacy synthetic IDs; no privilege is granted by source identifier alone."""
    m=re.search(r'(\d+)\s*$',str(raw))
    if not m:return None
    n=int(m.group(1))
    if n not in (1,2,3): return None
    prefix={'marketing':'market','technical':'tech','qa':'qa','agency':'agency'}[role]
    return f'{prefix}{n}'

def proposal(md,brand,market,change,languages,components):
    impact=impact_assessment(brand,market,change,languages,components)
    cr={'brand':brand,'market':market,'components':impact['components']}
    legacy=resolve_assignments(cr,md)
    proposed={}; diagnostics=[]
    for r in legacy:
        role=r['role']; mapped=None; key=None
        if role=='Brand/Marketing Reviewer': key='marketing'
        elif role=='Technical Reviewer': key='technical'
        elif role=='QA Authority': key='qa'
        elif role.startswith('Agency — '): key='agency'
        elif role=='Artwork Approver':
            diagnostics.append('Legacy Artwork Approver is intentionally retired; PM owns the checkpoint and final release.')
            continue
        if key and r['status']=='PROPOSED': mapped=to_demo_user(r['assignment'],key)
        if key=='agency':
            proposed.setdefault('agency_by_component',{})[role.replace('Agency — ','')]=mapped
        elif key: proposed[key]=mapped
        diagnostics.append(f'{role}: {r["assignment"]} → {mapped or "PM confirmation required"} ({r["status"]}; {r["basis"]})')
    agency_set=set(v for v in proposed.get('agency_by_component',{}).values() if v)
    if len(agency_set)==1 and len(proposed.get('agency_by_component',{}))==len(components) and all(proposed['agency_by_component'].values()):
        proposed['agency']=next(iter(agency_set))
    else:
        proposed['agency']=None
        diagnostics.append('CR-level agency needs PM confirmation: component eligibility recommendations differ or are missing. One agency is required for ALL COs.')
    return impact,proposed,diagnostics
