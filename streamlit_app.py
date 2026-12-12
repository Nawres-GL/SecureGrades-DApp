import argparse
from datetime import datetime
import requests
import streamlit as st
from config import NODES, TEACHER, STUDENTS, COURSES, DIFFICULTY
p=argparse.ArgumentParser(); p.add_argument('--node',type=int,choices=NODES,required=True); port=p.parse_args().node
actor,role=NODES[port]; base=f'http://127.0.0.1:{port}'
st.set_page_config(page_title=f'SecureGrades | {actor}',page_icon='🔐',layout='wide')
st.markdown('''<style>.block-container{padding-top:2rem;max-width:1250px} [data-testid="stMetric"]{border:1px solid #78849955;border-radius:14px;padding:15px} </style>''',unsafe_allow_html=True)

def api(path,body=None):
    try:
        r=requests.get(base+path,timeout=15) if body is None else requests.post(base+path,json=body,timeout=120)
        data=r.json()
        if not r.ok: st.error(data.get('error',data.get('message','Request failed'))); return None
        return data
    except requests.RequestException: st.error(f'Node {port} is unavailable. Restart its API.'); return None
    except ValueError: st.error('Invalid API response'); return None

st.sidebar.title('🔐 SecureGrades'); st.sidebar.markdown(f'**{actor}**'); st.sidebar.caption(f'{role} · API {port} · UI {port+3500}')
page=st.sidebar.radio('Navigation',(['Publish grade'] if port==TEACHER else [])+['Grade records','Blockchain explorer','Network & consensus','Integrity laboratory'])
st.sidebar.caption('RSA-OAEP · RSA-PSS · Fernet · SHA-256 · PoW 4')
st.sidebar.button('Refresh state')
st.title('SecureGrades')
st.caption(f'{actor} | {role} | Node {port}')
# Refresh the visible local clock without disturbing widget state on recent Streamlit.
if hasattr(st,'fragment'):
    @st.fragment(run_every='1s')
    def clock(): st.caption('Computer local time: '+datetime.now().astimezone().strftime('%Y-%m-%d %H:%M:%S %Z (%z)'))
    clock()
else: st.caption('Computer local time: '+datetime.now().astimezone().strftime('%Y-%m-%d %H:%M:%S %Z (%z)'))
s=api('/status')
if not s: st.stop()
a,b,c=st.columns(3); a.metric('Blocks',s['blocks']); b.metric('Published records',s['blocks']-1); c.metric('Chain integrity','Valid' if s['valid'] else 'INVALID')
if not s['valid']: st.error(s['reason']+' — local chain refused. Synchronize with valid peers to recover.')
if page=='Publish grade':
    st.header('Publish an immutable grade')
    with st.form('publish'):
        student=st.selectbox('Student',STUDENTS,format_func=lambda p:NODES[p][0]); course=st.selectbox('Course',COURSES); grade=st.number_input('Grade / 20',min_value=0.0,max_value=20.0,step=0.25,value=14.0)
        submit=st.form_submit_button('Encrypt, sign, mine & broadcast',type='primary',disabled=not s['valid'])
    if submit:
        with st.spinner('Mining with difficulty 4…'): result=api('/publish',{'student':student,'course':course,'grade':grade})
        if result:
            st.success(f"Grade published in block {result['block']['index']}. Replacement forbidden."); st.json(result); st.info('Use Refresh state to update counters.')
elif page=='Grade records':
    st.header('Grade records'); st.caption('Your node decrypts only records for which it has an encrypted session key.')
    rows=api('/records')
    if rows is not None:
        if not rows: st.info('No published grades yet.')
        for row in rows:
            with st.container(border=True):
                st.subheader(f"Block #{row['block']} · {row.get('student','Other student')}")
                if 'course' in row: st.write('Course: '+row['course'])
                if 'grade' in row: st.success(f"Authorized decryption: {row['grade']:g}/20")
                else: st.warning(row['access']+' — grade value unreadable')
                st.caption('Encrypted grade (same ciphertext on every node)'); st.code(row['encrypted_grade'],language=None)
elif page=='Blockchain explorer':
    st.header('Local blockchain'); st.caption(f'Proof of Work difficulty: {DIFFICULTY}')
    res=api('/chain')
    if res:
        for block in reversed(res['chain']):
            with st.expander(f"Block #{block['index']} · {block['hash'][:16]}…",expanded=block['index']==len(res['chain'])-1): st.json(block)
elif page=='Network & consensus':
    st.header('Peer network & consensus'); st.caption('Longest valid chain; deterministic tip-hash tie-break at equal length.')
    if st.button('Synchronize peers',type='primary'):
        result=api('/sync',{})
        if result: st.json(result)
    rows=api('/network')
    if rows:
        st.dataframe([{'Node':r['port'],'Actor':r['actor'],'Status':'Online' if r['online'] else 'Offline','Blocks':r.get('blocks'),'Valid':r.get('valid'),'Tip hash':r.get('tip')} for r in rows],use_container_width=True,hide_index=True)
        if all(r['online'] and r.get('valid') for r in rows) and len({r['tip'] for r in rows})==1: st.success('All five nodes agree on the same valid chain.')
        else: st.warning('Not all nodes are online and synchronized.')
else:
    st.header('Integrity laboratory'); st.warning('Controlled local experiment: this changes the actual local ledger. Keep another valid peer online to repair it.')
    if s['blocks']<2: st.info('Publish a grade first.'); st.stop()
    idx=st.selectbox('Block to inspect',list(range(1,s['blocks'])))
    if st.button('Verify original and modified signature'):
        result=api('/verify',{'index':idx})
        if result: st.json(result)
    confirm=st.checkbox('I confirm modification of this local test ledger only')
    if st.button('Modify encrypted data in local block',disabled=not confirm or not s['valid'],type='primary'):
        result=api('/tamper',{'index':idx})
        if result:
            st.session_state[f'tamper_{port}']=result
    result=st.session_state.get(f'tamper_{port}')
    if result:
        st.subheader('Tampering evidence'); st.json(result)
        now=api('/status')
        if now and not now['valid']: st.error('MODIFICATION DETECTED — chain rejected: '+now['reason'])
        elif now: st.success('Local ledger is valid again.')
    if st.button('Repair from valid peers'):
        result=api('/sync',{})
        if result:
            st.json(result); st.session_state.pop(f'tamper_{port}',None)
            if result['status']['valid']: st.success('Valid chain restored. Refresh state.')
