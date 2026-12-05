import streamlit as st
from pathlib import Path
import os
from engine import connect,init,users,create,claim,submit_proof,act,inbox,cr_info,co_info,documents,get_document,save_mde,mde_info,notifications,mark_notification_read
from mde import master,choices,all_components,proposal
from engine import add_cr_communication,cr_communications,get_cr_communication_attachment,search_change_records,shared_component_conflicts

st.set_page_config(page_title='Project Phoenix | Artwork Workflow',layout='wide',page_icon='🟠')
st.markdown('''<style>
.stApp,[data-testid="stAppViewContainer"]{background:#ffffff;color:#202b26}
[data-testid="stSidebar"]{background:#f6f8f6}
.block-container{padding-top:5.5rem!important;max-width:1450px}
[data-testid="stHeader"]{background:#ffffff!important}
[data-testid="stToolbar"]{background:#ffffff!important}
@media (max-width: 768px){.block-container{padding-top:5.75rem!important}}
h1,h2,h3{color:#155C37!important}
.stButton>button[kind="primary"],button[kind="primary"]{background:#e87920!important;border-color:#e87920!important;color:white!important}
[data-testid="stMetric"]{background:#f7f9f7;border:1px solid #e4eae5;border-radius:10px;padding:12px}
</style>''',unsafe_allow_html=True)
BASE=Path(__file__).resolve().parent
from guest import new_session, sample_document
MODE='sandbox'
if 'guest_db' not in st.session_state:
    st.session_state.guest_db=new_session()
conn=st.session_state.guest_db
USERS=users()
with st.sidebar:
    st.title('PHOENIX')
    st.caption('Independent evaluation · fictional data only')
    user=st.selectbox('Switch demonstration role',list(USERS),format_func=lambda u:f'{u.upper()} — {USERS[u]["role"]}')
    if st.button('Reset my demonstration'):
        conn.close()
        st.session_state.clear()
        st.rerun()
    st.caption('Session-only records. Refresh or disconnect may reset your work. No real identities or electronic signatures.')
st.markdown('''<div style="display:flex;align-items:center;gap:14px;margin-bottom:8px"><div style="width:54px;height:54px;border-radius:12px;background:linear-gradient(135deg,#f49a36,#176B43);display:flex;align-items:center;justify-content:center;color:white;font-weight:800;font-size:32px">P</div><div><div style="color:#e87920;font-size:29px;font-weight:800">Project Phoenix</div><div style="color:#155C37;font-size:16px;font-weight:650">Artwork Intelligence</div></div></div>''',unsafe_allow_html=True)
st.caption('v8.2.6 guest evaluation · synthetic data only · session isolated · not validated for production')
page=st.radio('Workspace navigation',['Home','My inbox','Impact Intelligence','Change Control','CR / CO tracker','Impact Map','Audit history'],horizontal=True)
if page=='Impact Intelligence':
    if not user.startswith(('pm','market','tech')):
        st.warning('Only PM, Marketing or Technical users may initiate a request.')
    else:
        st.subheader('1 · Impact assessment → MDE → parent CR + linked COs')
        st.caption('Original v7 illustrative impact rules and Excel master mappings. PM must confirm proposed scope and accountable owners; this is not autonomous AI or validated regulatory decision-making.')
        md=master()
        with st.form('impact_and_create'):
            title=st.text_input('Change request title',value='Synthetic artwork update')
            a,b,c=st.columns(3)
            brand=a.selectbox('Fictional brand',choices(md,'Brands','brand'))
            market=b.selectbox('Market',choices(md,'Markets','market'))
            change=c.selectbox('Change type',choices(md,'Change_Types','change_type'))
            langs=st.multiselect('Languages',choices(md,'Languages','language'),default=['English'])
            comps=st.multiselect('Potential affected components (not limited to Carton/Tube)',all_components(md),default=['Carton','Tube'])
            extra=st.text_input('Other component types (optional; comma-separated)',placeholder='e.g. Tray, Display carton')
            source=sample_document(st,'Required supporting source PDF for impact assessment',type='pdf',key='impact_source')
            run=st.form_submit_button('Run impact assessment and MDE recommendations',type='primary')
        if run and (source is None or not source.getvalue().startswith(b'%PDF-')):
            st.error('Upload a valid supporting source PDF before running the impact assessment.')
        elif run:
            st.session_state['impact_source_snapshot']=(source.name,source.getvalue())
            components=list(dict.fromkeys(comps+[x.strip() for x in extra.split(',') if x.strip()]))
            if not components: st.error('Choose at least one affected component.')
            else:
                impact,proposed,diag=proposal(md,brand,market,change,langs,components)
                st.session_state['mde_draft']={'title':title,'brand':brand,'market':market,'change':change,'langs':langs,'components':components,'impact':impact,'proposed':proposed,'diag':diag}
        draft=st.session_state.get('mde_draft')
        if draft:
            st.markdown('### 2 · Review proposed component impact')
            st.dataframe(draft['impact']['components'],hide_index=True,use_container_width=True)
            st.info(draft['impact']['recommendation'])
            with st.expander('MDE rule explanations and mapping exceptions',expanded=True):
                for d in draft['diag']: st.write('• '+d)
            st.markdown('### 3 · PM confirms CR-level assignments')
            st.caption('Automatic recommendations are preselected when resolvable. If mappings are missing or conflict, PM explicitly selects an owner. One agency is inherited by ALL COs.')
            opts={k:[f'{k}{i}' for i in range(1,4)] for k in ('pm','agency','market','tech','qa')}
            def recommended_index(key,preferred):
                return opts[key].index(preferred) if preferred in opts[key] else 0
            with st.form('confirm_cr'):
                a,b,c=st.columns(3)
                pm=a.selectbox('Assigned PM',opts['pm'],index=recommended_index('pm',user if user.startswith('pm') else 'pm1'))
                agency=b.selectbox('One agency for entire CR',opts['agency'],index=recommended_index('agency',draft['proposed'].get('agency')))
                marketing=c.selectbox('Marketing reviewer',opts['market'],index=recommended_index('market',draft['proposed'].get('marketing')))
                d,e=st.columns(2)
                technical=d.selectbox('Technical / Packaging / Site reviewer',opts['tech'],index=recommended_index('tech',draft['proposed'].get('technical')))
                qa=e.selectbox('QA authority',opts['qa'],index=recommended_index('qa',draft['proposed'].get('qa')))
                st.markdown('#### Authoritative briefs for every CO')
                st.caption('Upload one PM-controlled annotated brief per affected component. Each is retained inside its CO and is available to the agency and reviewers.')
                briefs={component:sample_document(st,f'{component} — annotated brief PDF',type='pdf',key=f'createbrief_{component}') for component in draft['components']}
                rationale=st.text_area('PM confirmation / mapping exception rationale',placeholder='Why the proposed owner was confirmed or overridden')
                confirmed=st.checkbox('I confirm the impact scope and responsible owners; these are proposals requiring human review.')
                submitted=st.form_submit_button('Create parent CR, all COs and assigned agency tasks',type='primary')
                if submitted:
                    if not confirmed: st.error('PM confirmation is required.')
                    elif not all(f is not None and f.getvalue().startswith(b'%PDF-') for f in briefs.values()): st.error('Each selected component must have an annotated brief PDF before agency tasks are generated.')
                    else:
                        try:
                            cr=create(conn,draft['title'],pm,agency,marketing,technical,qa,draft['components'],briefs={k:(v.name,v.getvalue()) for k,v in briefs.items()})
                            save_mde(conn,cr,user,draft['brand'],draft['market'],draft['change'],draft['langs'],draft['impact'],draft['proposed'],rationale)
                            from engine import save_doc,log
                            with conn:
                                first=conn.execute('SELECT id FROM co WHERE cr_id=? ORDER BY id LIMIT 1',(cr,)).fetchone()['id']
                                srcname,srcdata=st.session_state['impact_source_snapshot']
                                save_doc(conn,first,0,'SOURCE',f'SOURCE_{srcname}',srcdata,user)
                                log(conn,cr,None,user,'IMPACT_SOURCE_RETAINED',srcname)
                            del st.session_state['mde_draft']
                            st.success(f'CR-PHX-{cr:04d}: {len(draft["components"])} COs created, one agency ({agency}) assigned to all. Next: PM uploads authoritative briefs, then agency claims development.')
                        except Exception as ex: st.error(str(ex))
elif page=='Change Control':
    st.subheader('Change Control · Active CR / CO management')
    st.caption('Impact Intelligence creates and assesses requests. Change Control manages the resulting CRs, component orders, assigned owners and retained documents.')
    crs=conn.execute('SELECT * FROM cr ORDER BY id DESC').fetchall()
    if not crs: st.info('No change requests yet. Start in Impact Intelligence to assess and create a CR.')
    else:
        chosen=st.selectbox('Select change request',[r['id'] for r in crs],format_func=lambda i:f'CR-PHX-{i:04d} · '+next(r['title'] for r in crs if r['id']==i),key='control_cr')
        cr=cr_info(conn,chosen)
        st.markdown('#### CR-level communications & requester instructions')
        st.caption('Retain change instructions, clarifications, omitted changes and requester emails as PDF. This does not automatically alter approved scope; PM must assess any scope change.')
        with st.expander('Add communication to this CR',expanded=False):
            with st.form(f'comm_form_{chosen}',clear_on_submit=True):
                comm_category=st.selectbox('Communication type',['Requester instruction','Scope change','Clarification','Omitted change','Meeting notes','Other'])
                comm_subject=st.text_input('Subject / reference')
                comm_details=st.text_area('Communication text and action required')
                comm_pdf=sample_document(st,'Optional PDF attachment (e.g. saved requester email)',type='pdf',key=f'comm_upload_{chosen}')
                comm_submit=st.form_submit_button('Save CR communication')
            if comm_submit:
                try:
                    add_cr_communication(conn,chosen,user,comm_category,comm_subject,comm_details,(comm_pdf.name,comm_pdf.getvalue()) if comm_pdf else None)
                    st.success('Communication retained at CR level.');st.rerun()
                except Exception as ex: st.error(str(ex))
        communications=cr_communications(conn,chosen)
        if communications:
            st.dataframe([{'Date':x['created'],'Type':x['category'],'Subject':x['subject'],'By':x['uploaded_by'],'Attachment':x['filename'] or '—'} for x in communications],hide_index=True,use_container_width=True)
            comm_id=st.selectbox('View communication',[x['id'] for x in communications],format_func=lambda i:next(f'#{i} · {x["subject"]}' for x in communications if x['id']==i),key='comm_view')
            item=next(x for x in communications if x['id']==comm_id)
            st.info(item['message'])
            if item['filename']:
                attach=get_cr_communication_attachment(conn,comm_id)
                st.download_button('Download communication PDF',attach['data'],attach['filename'],mime='application/pdf',key=f'comm_download_{comm_id}')
        st.markdown('#### Parallel CRs / shared component alert')
        overlaps=shared_component_conflicts(conn,chosen)
        if overlaps:
            st.warning('Potential concurrent changes detected. Check product, market, SKU and scope before coordinating releases.')
            st.dataframe(overlaps,hide_index=True,use_container_width=True)
        else: st.success('No active CR with the same component type found in this demonstration database.')
        st.caption('This is a component-name overlap screen, NOT a validated shared-SKU/component identity check. Different products can share a component type.')
        st.write(f'**Accountable PM:** {cr["pm"]} · **Agency:** {cr["agency"]} · **Marketing:** {cr["marketing"]} · **Technical:** {cr["technical"]} · **QA:** {cr["qa"]}')
        cos=conn.execute('SELECT * FROM co WHERE cr_id=? ORDER BY id',(chosen,)).fetchall()
        st.dataframe([{'CO':f'CO-{c["id"]:04d}','Component':c['component'],'Stage':c['stage'],'Current proof':f'P{c["proof_version"]}'} for c in cos],hide_index=True,use_container_width=True)
        selected_co=st.selectbox('Manage component documents',[c['id'] for c in cos],format_func=lambda i:next(f'CO-{i:04d} · {c["component"]}' for c in cos if c['id']==i),key='control_co')
        stored=documents(conn,selected_co)
        if stored:
            st.dataframe([{'Version':f'P{d["proof_version"]}','Type':d['kind'],'File':d['filename'],'Uploaded by':d['uploaded_by'],'Date':d['created']} for d in stored],hide_index=True,use_container_width=True)
            docid=st.selectbox('Retained PDF',[d['id'] for d in stored],format_func=lambda i:next(d['filename'] for d in stored if d['id']==i),key='control_doc')
            selected_doc=get_document(conn,docid)
            st.download_button('Download selected retained document',selected_doc['data'],selected_doc['filename'],mime='application/pdf',key='control_download')
        if user==cr['pm']:
            revised=sample_document(st,'Upload new version of PM-controlled annotated brief',type='pdf',key=f'control_brief_{selected_co}')
            if st.button('Retain revised brief',disabled=revised is None):
                try:
                    from engine import save_doc,log
                    with conn:
                        save_doc(conn,selected_co,co_info(conn,selected_co)['proof_version'],'BRIEF',revised.name,revised.getvalue(),user)
                        log(conn,chosen,selected_co,user,'BRIEF_VERSION_ADDED',revised.name)
                    st.rerun()
                except Exception as ex: st.error(str(ex))

elif page=='My inbox':
    st.subheader(f'My actionable tasks · {user}')
    tasks=inbox(conn,user)
    pending=sum(t['status']=='pending' for t in tasks)
    claimed=sum(t['status']=='claimed' for t in tasks)
    overdue_note='Tasks remain assigned while switching roles or pages in this session. Refresh or disconnect may reset the demonstration.'
    m1,m2,m3=st.columns(3)
    m1.metric('My open tasks',len(tasks));m2.metric('Not yet claimed',pending);m3.metric('Claimed / in progress',claimed)
    import pandas as pd
    st.bar_chart(pd.DataFrame({'Tasks':[pending,claimed]},index=['Pending','Claimed']),horizontal=True,height=180)
    st.caption(overdue_note)
    with st.expander('Team workload (active tasks by assigned owner)',expanded=False):
        workload=conn.execute("SELECT actor,status,COUNT(*) n FROM tasks t JOIN co c ON c.id=t.co_id WHERE t.status IN ('pending','claimed') AND t.stage=c.stage GROUP BY actor,status ORDER BY actor,status").fetchall()
        import pandas as pd
        if workload:
            df=pd.DataFrame([dict(x) for x in workload]).pivot(index='actor',columns='status',values='n').fillna(0)
            st.bar_chart(df,stack=True,height=240)
            st.caption('Team-wide demonstration view. For production, restrict to authorised team leads.')
        else: st.caption('No active team tasks.')
    with st.expander('Automatic task notifications (local demo outbox)',expanded=False):
        notices=notifications(conn,user)
        if notices:
            for n in notices[:25]:
                st.write(('● ' if n['status']=='unread' else '✓ ')+n['message']+' · '+n['created'])
                if n['status']=='unread' and st.button('Mark read',key=f'notice_{n["id"]}'):
                    mark_notification_read(conn,n['id'],user);st.rerun()
        else: st.caption('No notifications yet. New task assignments create notifications automatically.')
        st.caption('Outlook delivery is NOT configured. No external emails are sent.')
    if not tasks: st.info('No current tasks assigned to this account. This is a real queue: completed and cancelled tasks are excluded.')
    for t in tasks:
        with st.container(border=True):
            st.markdown(f'**CR-PHX-{t["cr_id"]:04d} · {t["component"]} · {t["stage"].replace("_"," ")}**')
            st.caption(f'CO-{t["co_id"]:04d} · {t["title"]} · Proof P{t["proof_version"]} · {t["status"]}')
            if t['status']=='pending':
                if st.button('Claim my task',key=f'claim{t["id"]}',type='primary'):
                    try: claim(conn,t['co_id'],user);st.rerun()
                    except Exception as ex: st.error(str(ex))
            else:
                co=t['co_id'];stage=t['stage']
                if stage=='AGENCY':
                    st.write('Upload the next proof. Submission completes this agency task and creates PM QC.')
                    pdf=sample_document(st,'Agency proof PDF',type='pdf',key=f'proof{co}')
                    if st.button('Submit proof to assigned PM',key=f'submit{co}',type='primary',disabled=pdf is None):
                        try: submit_proof(conn,co,user,pdf.name,pdf.getvalue());st.rerun()
                        except Exception as ex: st.error(str(ex))
                else:
                    docs=documents(conn,co)
                    if docs:
                        brief=[d for d in docs if d['kind'] in ('BRIEF','CORRECTION')]
                        proofs=[d for d in docs if d['kind']=='PROOF']
                        left,right=st.columns(2)
                        for column,choices,label in ((left,brief,'Retained brief / correction'),(right,proofs,'Current / prior agency proof')):
                            with column:
                                st.write('**'+label+'**')
                                if choices:
                                    chosen=st.selectbox(label,[d['id'] for d in choices],format_func=lambda x:next(f'{d["filename"]} · P{d["proof_version"]}' for d in choices if d['id']==x),key=f'pick{co}{label}')
                                    doc=get_document(conn,chosen)
                                    st.download_button('Download selected PDF',doc['data'],doc['filename'],mime='application/pdf',key=f'down{co}{label}')
                                    import base64
                                    encoded=base64.b64encode(doc['data']).decode('ascii')
                                    import fitz
                                    with fitz.open(stream=doc['data'],filetype='pdf') as preview:
                                        if len(preview): st.image(preview[0].get_pixmap(matrix=fitz.Matrix(1,1)).tobytes('png'),caption='Page 1 preview')
                                else: st.warning('No retained document of this type in the CO.')
                    else: st.warning('No documents yet.')
                    with st.expander('Automated PDF text comparison — advisory only',expanded=True):
                        st.caption('Compares retained brief/correction against the CURRENT agency proof. Results are advisory and never replace reviewer judgement.')
                        current_version=co_info(conn,co)['proof_version']
                        proof_doc=next((d for d in reversed(docs) if d['kind']=='PROOF' and d['proof_version']==current_version),None)
                        # Prefer the most recent correction brief, otherwise latest original brief.
                        source_doc=next((d for d in reversed(docs) if d['kind'] in ('CORRECTION','BRIEF')),None)
                        if not source_doc or not proof_doc:
                            st.warning('Comparison needs a retained brief and a current agency proof.')
                        else:
                            try:
                                from comparison import compare_pdfs
                                report=compare_pdfs(get_document(conn,source_doc['id'])['data'],get_document(conn,proof_doc['id'])['data'])
                                c1,c2,c3=st.columns(3)
                                c1.metric('Extracted text similarity',str(report['similarity_percent'])+'%' if report['similarity_percent'] is not None else 'N/A')
                                c2.metric('Source PDF annotations',report['brief_annotations'])
                                c3.metric('Proof PDF annotations',report['proof_annotations'])
                                st.caption(f"Source: {source_doc['filename']} · Proof: {proof_doc['filename']}")
                                if report['brief_text_chars']==0 or report['proof_text_chars']==0:
                                    st.warning('One PDF has no extractable text. This comparison cannot assess scanned/raster artwork.')
                                if report['brief_pages']!=report['proof_pages']:
                                    st.warning(f"Page count differs: source {report['brief_pages']} / proof {report['proof_pages']}")
                                if report['removed'] or report['added']:
                                    l,r=st.columns(2)
                                    l.write('**Text present in source but not matched in proof**');l.code(' '.join(report['removed'])[:1500] or 'None')
                                    r.write('**Text added in proof**');r.code(' '.join(report['added'])[:1500] or 'None')
                                else: st.success('No differences found in extracted text tokens (not a visual proofing pass).')
                                if report['brief_annotation_details']:
                                    st.write('**PDF annotations found in source:**')
                                    for pg,kind,content in report['brief_annotation_details']:
                                        st.write(f'Page {pg} · {kind}: {content or "(no note text)"}')
                                st.caption(report['limitations'])
                            except Exception as ex:
                                st.warning(f'Comparison unavailable for these PDFs: {ex}')
                    st.markdown('#### Controlled gate checklist and decision')
                    stage=t['stage']
                    stage_label={'PM_QC':'PM internal QC','REVIEW':'Artwork Review (independent)','PM_REVIEW_GATE':'PM review completion checkpoint','FORMAL':'Formal Approval (independent)','QA':'QA approval','PM_RELEASE':'PM final release'}.get(stage,stage)
                    st.write('**'+stage_label+'** · Proof P'+str(co_info(conn,co)['proof_version']))
                    checks={
                      'PM_QC':['Current proof compared with authoritative annotated brief','Text, artwork content and market requirements checked','Barcode, specifications and component details checked','Document versions and correction history checked','No unresolved critical discrepancy'],
                      'REVIEW':['Correct proof version and component selected','Content appropriate to my assigned function','Requested changes and prior comments reviewed','No outstanding concerns for my function'],
                      'PM_REVIEW_GATE':['Both independent review decisions recorded','Both reviewers approved the current proof','No open correction instructions','Ready to initiate formal approval'],
                      'FORMAL':['Correct current proof version confirmed','Final content checked for my function','Review comments resolved','Approval decision attributable to my account'],
                      'QA':['Current proof and approval history checked','Required Marketing and Technical approvals present','Controlled document history and change evidence checked','No unresolved quality issue'],
                      'PM_RELEASE':['QA approval verified','Correct proof and version selected for release','Printer/supplier handoff details checked','Release authorised by assigned PM']}
                    selected_checks=[st.checkbox(item,key=f'gatecheck_{t["id"]}_{j}') for j,item in enumerate(checks.get(stage,[]))]
                    reasons=['Text / spelling / translation','Regulatory or market content','Barcode / coding / variable data','Artwork layout / graphics / colour','Technical / packaging specification','Missing / inconsistent source brief','Quality / compliance concern','Other — explain below']
                    reason=st.selectbox('Rejection category', ['Select a reason']+reasons,key=f'reason{t["id"]}')
                    note=st.text_area('Decision rationale / correction instructions',key=f'note{t["id"]}')
                    correction=sample_document(st,'Optional externally annotated correction PDF',type='pdf',key=f'corr{t["id"]}')
                    st.caption('Or create a page-linked PDF annotation directly from the retained agency proof, without downloading it.')
                    annotation_page=st.number_input('Proof page to annotate',min_value=1,value=1,step=1,key=f'annot_page{t["id"]}')
                    annotation_text=st.text_area('Page-specific correction note (optional)',key=f'annot_text{t["id"]}')
                    def correction_package():
                        if correction: return (correction.name,correction.getvalue())
                        if annotation_text.strip():
                            from annotations import annotate_pdf
                            proofs=[d for d in documents(conn,co) if d['kind']=='PROOF']
                            if not proofs: raise ValueError('No agency proof available to annotate')
                            current=next((d for d in reversed(proofs) if d['proof_version']==co_info(conn,co)['proof_version']),None)
                            if not current: raise ValueError('Current proof not found')
                            pdf=get_document(conn,current['id'])
                            return (f'CO-{co}_P{current["proof_version"]}_Corrections.pdf',annotate_pdf(pdf['data'],int(annotation_page),annotation_text,user))
                        return None
                    a,b=st.columns(2)
                    if a.button('Approve / pass this gate',key=f'approve{t["id"]}',type='primary'):
                        try:
                            if not all(selected_checks): st.error('Complete all gate checklist items before approval.')
                            else: act(conn,co,user,'approve','Checklist confirmed: '+str(len(selected_checks))+'/'+str(len(selected_checks))+'. '+note,None);st.rerun()
                        except Exception as ex: st.error(str(ex))
                    if b.button('Reject → return to agency',key=f'reject{t["id"]}'):
                        try:
                            if reason=='Select a reason': st.error('Select the rejection category.')
                            elif not note.strip(): st.error('Explain the correction required.')
                            elif correction is None and not annotation_text.strip(): st.error('Attach an annotated correction PDF or add a page-linked correction note.')
                            else: act(conn,co,user,'reject',f'{reason}: {note}',correction_package());st.rerun()
                        except Exception as ex: st.error(str(ex))
elif page=='CR / CO tracker':
    st.subheader('Live CR / CO stages')
    query=st.text_input('Search CR number, CO number, title or component',placeholder='CR-PHX-0001, CO-0002, Carton…',key='tracker_search')
    matches=search_change_records(conn,query)
    st.caption(f'{len(matches)} matching component order(s)')
    if matches:
        st.dataframe([{'CR':f'CR-PHX-{r["cr_id"]:04d}','CO':f'CO-{r["co_id"]:04d}','Title':r['title'],'Component':r['component'],'Stage':r['stage'],'PM':r['pm'],'Agency':r['agency']} for r in matches],hide_index=True,use_container_width=True)
    elif query: st.info('No matching CR / CO records.')
    rows=conn.execute('SELECT c.id,c.cr_id,c.component,c.stage,c.proof_version,c.qc_pass,r.title,r.pm,r.agency,r.marketing,r.technical,r.qa FROM co c JOIN cr r ON r.id=c.cr_id ORDER BY c.cr_id,c.id').fetchall()
    if rows: st.dataframe([dict(r) for r in rows],hide_index=True,use_container_width=True)
    else: st.info('No CRs yet. Create one to begin.')
    st.caption('Each CO advances only after its own required decisions. A parent CR is not considered complete until all its COs are RELEASED.')
    with st.expander('CR / CO document history and retained briefs',expanded=False):
        co_rows=conn.execute('SELECT c.id,c.cr_id,c.component,r.pm FROM co c JOIN cr r ON r.id=c.cr_id ORDER BY c.id DESC').fetchall()
        if co_rows:
            selected_co=st.selectbox('Component order', [r['id'] for r in co_rows],format_func=lambda x:next(f'CR-PHX-{r["cr_id"]:04d} · CO-{x:04d} · {r["component"]}' for r in co_rows if r['id']==x))
            stored=documents(conn,selected_co)
            if stored:
                st.dataframe([dict(x) for x in stored],hide_index=True,use_container_width=True)
                doc_id=st.selectbox('Select retained document',[d['id'] for d in stored],format_func=lambda x:next(f'{d["kind"]}: {d["filename"]}' for d in stored if d['id']==x))
                doc=get_document(conn,doc_id)
                st.download_button('Download selected PDF',doc['data'],doc['filename'],mime='application/pdf')
            if user==next(r['pm'] for r in co_rows if r['id']==selected_co):
                newbrief=sample_document(st,'Upload revised authoritative annotated brief (new retained version)',type='pdf',key=f'newbrief_{selected_co}')
                if st.button('Retain new brief version',disabled=newbrief is None):
                    from engine import save_doc,log
                    with conn:
                        save_doc(conn,selected_co,co_info(conn,selected_co)['proof_version'],'BRIEF',newbrief.name,newbrief.getvalue(),user)
                        log(conn,co_info(conn,selected_co)['cr_id'],selected_co,user,'BRIEF_VERSION_ADDED',newbrief.name)
                    st.rerun()

elif page=='Home':
    st.subheader('Artwork Intelligence · Overview')
    st.write('Impact assessment → MDE recommendations → CR / CO generation → agency proof → PM QC → independent Marketing and Technical review → formal approvals → QA → PM release.')
    total=conn.execute('SELECT COUNT(*) FROM cr').fetchone()[0]
    active=conn.execute("SELECT COUNT(*) FROM tasks WHERE actor=? AND status IN ('pending','claimed')",(user,)).fetchone()[0]
    a,b=st.columns(2);a.metric('Change requests',total);b.metric('Your active tasks',active)
    st.info('This is a rules-based demonstration using fictional data, not a validated GxP system or autonomous AI.')
elif page=='Impact Map':
    st.subheader('Impact Map · Change → components → accountable owners')
    crs=conn.execute('SELECT id,title,pm,agency,marketing,technical,qa FROM cr ORDER BY id DESC').fetchall()
    if not crs: st.info('Create a CR using Impact Intelligence first.')
    else:
        selected=st.selectbox('Select CR',[r['id'] for r in crs],format_func=lambda x:f'CR-PHX-{x:04d} · '+next(r['title'] for r in crs if r['id']==x))
        cr=next(r for r in crs if r['id']==selected)
        st.markdown(f'### CR-PHX-{selected:04d} · {cr["title"]}')
        co_rows=conn.execute('SELECT id,component,stage,proof_version FROM co WHERE cr_id=? ORDER BY id',(selected,)).fetchall()
        st.dataframe([{'CO':f'CO-{r["id"]:04d}','Component':r['component'],'Stage':r['stage'],'Proof':f'P{r["proof_version"]}'} for r in co_rows],hide_index=True,use_container_width=True)
        st.markdown('#### Visual routing and impact relationships')
        def nodeid(value): return ''.join(c if c.isalnum() else '_' for c in value)
        dot=['digraph Phoenix {','rankdir=TB;','graph [bgcolor="transparent",pad="0.3",nodesep="0.35",ranksep="0.55"];','node [shape=box,style="rounded,filled",fillcolor="#F1F7F2",color="#155C37",fontcolor="#173C2A",fontname="Arial"];','edge [color="#E87920",arrowsize=0.7];',f'root [label="CR-PHX-{selected:04d}\n{cr["title"][:40]}",fillcolor="#FFF2E4",color="#E87920"];']
        for c in co_rows:
            ident=f'co_{c["id"]}'
            dot.append(f'{ident} [label="CO-{c["id"]:04d}\n{c["component"][:32]}\n{c["stage"]}"];')
            dot.append(f'root -> {ident};')
        for k in ('pm','agency','marketing','technical','qa'):
            dot.append(f'{k} [label="{k.title()}\n{cr[k]}",fillcolor="#F4F4F4"];')
        for c in co_rows:
            dot.append(f'co_{c["id"]} -> agency [style=dashed];')
        dot.append('agency -> pm [label="P1 / PM QC"];')
        dot.append('pm -> marketing [label="Review / Approval"];')
        dot.append('pm -> technical [label="Review / Approval"];')
        dot.append('marketing -> qa [style=dashed];')
        dot.append('technical -> qa [style=dashed];')
        dot.append('qa -> pm [label="Final release",style=dotted];')
        dot.append('}')
        st.graphviz_chart('\n'.join(dot),use_container_width=True)
        st.caption('Routing diagram is a process illustration. Current stages appear inside CO nodes; dotted arrows do not represent completed approvals.')
        st.markdown('#### Proposed and confirmed stakeholders')
        st.dataframe([{'Function':k.title(),'Assigned account':cr[k]} for k in ('pm','agency','marketing','technical','qa')],hide_index=True,use_container_width=True)
        m=mde_info(conn,selected)
        if m:
            import json
            st.markdown('#### MDE decision evidence')
            st.json({'brand':m['brand'],'market':m['market'],'change_type':m['change_type'],'proposed':json.loads(m['proposals_json']),'impact':json.loads(m['impact_json']),'confirmation_notes':m['decision_notes']})
        st.caption('The map displays persisted scope and decisions; it does not invent inferred dependencies.')
elif page=='Master data & MDE':
    st.subheader('Original Phoenix master data and MDE reference')
    st.caption('This is the preserved v7 workbook and deterministic decision rules; missing/conflicting mapping rows require human confirmation.')
    md=master()
    sheet=st.selectbox('Master data sheet',list(md.keys()))
    st.dataframe(md[sheet],hide_index=True,use_container_width=True)
    with open(BASE/'Phoenix_Master_Data.xlsx','rb') as f:
        st.download_button('Download original master workbook',f.read(),'Phoenix_Master_Data.xlsx')
    st.write('Impact classification: original `phoenix/engine.py` rules; stakeholder mappings: original Reviewer_Mapping; agency eligibility: original Agency_Mapping. Legacy Artwork Approver is retired in the new process.')
elif page=='Change Control Documents':
    st.subheader('Retained documents')
    rows=conn.execute('SELECT c.id,c.component,c.cr_id,r.pm,r.marketing,r.technical FROM co c JOIN cr r ON r.id=c.cr_id ORDER BY c.id DESC').fetchall()
    if not rows: st.info('Create a CR first.')
    else:
        choices={r['id']:r for r in rows}
        co=st.selectbox('Choose CO',list(choices),format_func=lambda i:f'CR-PHX-{choices[i]["cr_id"]:04d} / CO-{i:04d} / {choices[i]["component"]}')
        r=choices[co]
        docs=documents(conn,co)
        if docs:
            st.dataframe([dict(d) for d in docs],hide_index=True,use_container_width=True)
            selected=st.selectbox('Download retained version',[d['id'] for d in docs])
            doc=get_document(conn,selected)
            st.download_button('Download selected document',doc['data'],doc['filename'],mime='application/pdf')
        else: st.info('No documents stored for this CO.')
        if user==r['pm']:
            st.write('**PM-controlled source brief**')
            f=sample_document(st,'Add annotated source brief PDF (retained as new version)',type='pdf',key=f'brief{co}')
            if st.button('Save brief to repository',disabled=f is None):
                from engine import save_doc,log
                try:
                    with conn:
                        save_doc(conn,co,co_info(conn,co)['proof_version'],'BRIEF',f.name,f.getvalue(),user)
                        log(conn,r['cr_id'],co,user,'BRIEF_RETAINED',f.name)
                    st.rerun()
                except Exception as ex: st.error(str(ex))
        else: st.caption('Only the assigned PM may add the authoritative brief.')
else:
    st.subheader('Append-only event history')
    rows=conn.execute('SELECT * FROM audit ORDER BY id DESC LIMIT 500').fetchall()
    if rows: st.dataframe([dict(r) for r in rows],hide_index=True,use_container_width=True)
    else: st.info('No activity recorded yet.')
