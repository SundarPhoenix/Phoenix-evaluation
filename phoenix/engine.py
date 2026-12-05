from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
MASTER_PATH = BASE_DIR / 'Phoenix_Master_Data.xlsx'

def load_master_data():
    """Load configurable synthetic master data from the adjacent workbook."""
    if not MASTER_PATH.exists():
        raise FileNotFoundError(f'Master-data workbook not found: {MASTER_PATH}')
    book = pd.ExcelFile(MASTER_PATH)
    return {name: pd.read_excel(MASTER_PATH, sheet_name=name).fillna('') for name in book.sheet_names}

def impact_assessment(brand, market, change, languages, components):
    """Illustrative rules-based assessment; not an AI model or validated impact engine."""
    rows=[]
    for comp in components:
        cls='Content'; reason='Included in proposed scope; verify against controlled source evidence.'
        if comp=='Carton': cls='Content + Visual'; reason='Check market text, codes and visual content against controlled sources.'
        elif comp=='Tube': cls='Technical'; reason='Assess component technical feasibility and controlled specification.'
        elif comp=='Label': cls='Content + Technical'; reason='Assess content plus coding/technical attributes.'
        elif comp=='Leaflet': cls='Content + Regulatory'; reason='Check approved text, language and market-specific regulatory requirements.'
        elif comp=='Blister': cls='Technical + Packaging'; reason='Check component dimensions, material and technical artwork attributes.'
        rows.append({'component':comp,'affected':True,'classification':cls,'reason':reason})
    return {'brand':brand,'market':market,'change_type':change,'languages':languages,'components':rows,
            'recommendation':'Phoenix proposes the impact scope; an authorised PM confirms the scope before the CR is progressed.',
            'counts':{'Potential components':len(rows),'Markets':1,'Languages':len(languages),'Impact classes':len(set(x['classification'] for x in rows))}}

def resolve_assignments(cr, master_data):
    """Resolve one best-match assignment per required role; fail closed on gaps/conflicts."""
    out=[]
    mappings=master_data.get('Reviewer_Mapping', pd.DataFrame())
    required_roles=['Brand/Marketing Reviewer','Technical Reviewer','Artwork Approver','QA Authority']
    brand=str(cr.get('brand','')); market=str(cr.get('market',''))
    for role in required_roles:
        candidates=[]
        if not mappings.empty:
            for _, row in mappings.iterrows():
                if str(row.get('role','')) != role or str(row.get('active','YES')).upper() != 'YES':
                    continue
                row_brand=str(row.get('brand','')); row_market=str(row.get('market',''))
                if row_brand not in ('', '*', brand) or row_market not in ('', '*', market):
                    continue
                specificity=(1 if row_brand == brand else 0) + (1 if row_market == market else 0)
                candidates.append((specificity,row))
        if candidates:
            best=max(item[0] for item in candidates)
            selected=[row for spec,row in candidates if spec==best]
        else:
            selected=[]
        if len(selected)==1:
            row=selected[0]
            out.append({'role':role,'assignment':str(row.get('assignee_id','')),'basis':str(row.get('rule_basis','')),'status':'PROPOSED'})
        elif len(selected)==0:
            out.append({'role':role,'assignment':'UNASSIGNED','basis':'No active matching master-data row','status':'EXCEPTION'})
        else:
            out.append({'role':role,'assignment':'AMBIGUOUS','basis':f'{len(selected)} equally specific active matching rows; refine master data','status':'EXCEPTION'})
    agencies=master_data.get('Agency_Mapping', pd.DataFrame())
    for item in cr.get('components', []):
        comp=str(item.get('component','')); candidates=[]
        if not agencies.empty:
            for _, row in agencies.iterrows():
                if str(row.get('active','YES')).upper() != 'YES': continue
                row_market=str(row.get('market','')); row_component=str(row.get('component',''))
                if row_market not in ('', '*', market) or row_component not in ('', '*', comp): continue
                specificity=(1 if row_market == market else 0) + (1 if row_component == comp else 0)
                candidates.append((specificity,row))
        if candidates:
            best=max(item[0] for item in candidates)
            selected=[row for spec,row in candidates if spec==best]
        else:
            selected=[]
        if len(selected)==1:
            row=selected[0]
            out.append({'role':f'Agency — {comp}','assignment':str(row.get('agency_id','')),'basis':str(row.get('rule_basis','')),'status':'PROPOSED'})
        elif len(selected)==0:
            out.append({'role':f'Agency — {comp}','assignment':'UNASSIGNED','basis':'No active matching master-data row','status':'EXCEPTION'})
        else:
            out.append({'role':f'Agency — {comp}','assignment':'AMBIGUOUS','basis':f'{len(selected)} equally specific active matching rows; refine master data','status':'EXCEPTION'})
    return out
