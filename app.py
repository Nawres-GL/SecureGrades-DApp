import argparse, json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import requests
from config import NODES, TEACHER, DIFFICULTY
from crypto_utils import private, registry, decrypt_grade, verify
from blockchain import Ledger, validate, make_transaction

def serve(port):
    keys=registry(); key=private(port); ledger=Ledger(port,keys)
    def status():
        c=ledger.snapshot(); ok,reason=validate(c,keys)
        return {'port':port,'actor':NODES[port][0],'role':NODES[port][1],'blocks':len(c),'valid':ok,'reason':reason,'tip':c[-1]['hash'],'difficulty':DIFFICULTY}
    def network():
        rows=[]
        for p in NODES:
            try:
                s=status() if p==port else requests.get(f'http://127.0.0.1:{p}/status',timeout=2).json()
                rows.append({**s,'online':True})
            except Exception: rows.append({'port':p,'actor':NODES[p][0],'role':NODES[p][1],'online':False})
        return rows
    def broadcast():
        results={}; c=ledger.snapshot()
        if not validate(c,keys)[0]: return {'error':'Invalid local chain: not broadcast'}
        for p in NODES:
            if p==port: continue
            try: results[str(p)]=requests.post(f'http://127.0.0.1:{p}/receive',json={'chain':c},timeout=5).json()
            except Exception: results[str(p)]={'message':'Offline'}
        return results
    def sync():
        results={}
        for p in NODES:
            if p==port: continue
            try:
                c=requests.get(f'http://127.0.0.1:{p}/chain',timeout=4).json()['chain']
                _,results[str(p)]=ledger.adopt(c)
            except Exception: results[str(p)]='Offline or unavailable'
        return results
    def records():
        chain=ledger.snapshot(); ok,reason=validate(chain,keys)
        if not ok: raise ValueError('Invalid ledger: '+reason)
        rows=[]
        for b in chain[1:]:
            tx=b['data']; allowed=str(port) in tx['wrapped_keys']; role=NODES[port][1]
            if role=='Student' and tx['student']!=port:
                # Explicit ciphertext evidence without disclosing another student's grade.
                rows.append({'block':b['index'],'access':'Denied (other student)','encrypted_grade':tx['encrypted_grade']}); continue
            row={'block':b['index'],'student':NODES[tx['student']][0],'course':tx['course'],'access':'Authorized' if allowed else 'Metadata only','encrypted_grade':tx['encrypted_grade']}
            if allowed:
                try: row['grade']=decrypt_grade(tx,port,key)
                except Exception: row['access']='Decryption failed'
            rows.append(row)
        return rows
    class Handler(BaseHTTPRequestHandler):
        def reply(self,data,code=200):
            raw=json.dumps(data,ensure_ascii=False).encode(); self.send_response(code); self.send_header('Content-Type','application/json'); self.send_header('Content-Length',str(len(raw))); self.end_headers(); self.wfile.write(raw)
        def do_GET(self):
            try:
                if self.path=='/status': return self.reply(status())
                if self.path=='/chain': return self.reply({'chain':ledger.snapshot()})
                if self.path=='/network': return self.reply(network())
                if self.path=='/records': return self.reply(records())
                return self.reply({'error':'Not found'},404)
            except ValueError as e: return self.reply({'error':str(e)},400)
            except Exception: return self.reply({'error':'Request failed'},500)
        def do_POST(self):
            try:
                n=int(self.headers.get('Content-Length','0'))
                if not 0<=n<=10_000_000: return self.reply({'error':'Invalid body size'},400)
                payload=json.loads(self.rfile.read(n) or b'{}')
                if self.path=='/receive':
                    adopted,msg=ledger.adopt(payload['chain']); return self.reply({'adopted':adopted,'message':msg},400 if msg.startswith('Rejected') else 200)
                if self.path=='/sync':
                    result=sync(); return self.reply({'peers':result,'broadcast':broadcast(),'status':status()})
                if self.path=='/publish':
                    if port!=TEACHER: return self.reply({'error':'Only the teacher can publish grades'},403)
                    sync(); tx=make_transaction(payload['student'],payload['course'],payload['grade'],key,keys)
                    b=ledger.mine(tx); return self.reply({'block':b,'broadcast':broadcast()})
                if self.path=='/tamper': return self.reply(ledger.tamper(int(payload['index'])))
                if self.path=='/verify':
                    c=ledger.snapshot(); b=c[int(payload['index'])]; tx=b['data']
                    if not tx: raise ValueError('Select a grade block')
                    altered=dict(tx); altered['encrypted_grade']=('A' if tx['encrypted_grade'][0]!='A' else 'B')+tx['encrypted_grade'][1:]
                    return self.reply({'original_signature_valid':verify(tx,keys[TEACHER]),'modified_signature_valid':verify(altered,keys[TEACHER])})
                return self.reply({'error':'Not found'},404)
            except (ValueError,KeyError,TypeError,IndexError) as e: return self.reply({'error':str(e)},400)
            except Exception: return self.reply({'error':'Request failed'},500)
    server=ThreadingHTTPServer(('127.0.0.1',port),Handler)
    print(f'{NODES[port][0]} API on http://127.0.0.1:{port}',flush=True)
    server.serve_forever()
if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--port',type=int,choices=NODES,required=True); serve(p.parse_args().port)
