import copy, hashlib, json, math, os, threading, time, uuid
from config import DATA, TEACHER, REGISTRAR, STUDENTS, COURSES, DIFFICULTY
from crypto_utils import canonical, encrypt_grade, sign, verify, unb64

def digest(block):
    return hashlib.sha256(canonical({k:v for k,v in block.items() if k != 'hash'})).hexdigest()

def genesis():
    b = {'index':0,'previous_hash':'0','timestamp':0,'nonce':0,'data':None}
    b['hash'] = digest(b); return b

def make_transaction(student, course, grade, key, keys):
    if type(student) is not int or student not in STUDENTS or course not in COURSES:
        raise ValueError('Invalid student or course')
    if type(grade) not in (int,float) or not math.isfinite(grade) or not 0 <= grade <= 20:
        raise ValueError('Grade must be between 0 and 20')
    ciphertext, wrapped = encrypt_grade(grade, (TEACHER, student, REGISTRAR), keys)
    tx = {'id':str(uuid.uuid4()),'sender':TEACHER,'student':student,'course':course,'timestamp':time.time(),'encrypted_grade':ciphertext,'wrapped_keys':wrapped}
    tx['signature'] = sign(tx,key); return tx

def valid_transaction(tx, keys):
    try:
        if set(tx) != {'id','sender','student','course','timestamp','encrypted_grade','wrapped_keys','signature'}: return False
        if type(tx['sender']) is not int or tx['sender'] != TEACHER: return False
        if type(tx['student']) is not int or tx['student'] not in STUDENTS or tx['course'] not in COURSES: return False
        if str(uuid.UUID(tx['id'])) != tx['id']: return False
        if type(tx['timestamp']) not in (int,float) or not math.isfinite(tx['timestamp']): return False
        if set(tx['wrapped_keys']) != {str(p) for p in (TEACHER, tx['student'], REGISTRAR)}: return False
        if not all(len(unb64(v)) == 256 for v in tx['wrapped_keys'].values()): return False
        if not isinstance(tx['encrypted_grade'],str) or len(tx['encrypted_grade']) > 2048: return False
        return verify(tx,keys[TEACHER])
    except Exception: return False

def validate(chain, keys):
    try:
        if not isinstance(chain,list) or not chain or chain[0] != genesis(): return False,'Invalid genesis'
        pairs=set(); ids=set()
        for i,b in enumerate(chain[1:],1):
            if set(b) != {'index','previous_hash','timestamp','nonce','data','hash'} or type(b['index']) is not int or b['index'] != i: return False,f'Block {i}: invalid structure/index'
            if b['previous_hash'] != chain[i-1]['hash']: return False,f'Block {i}: broken previous hash'
            if type(b['nonce']) is not int or b['nonce'] < 0 or b['hash'] != digest(b) or not b['hash'].startswith('0'*DIFFICULTY): return False,f'Block {i}: hash/Proof of Work mismatch'
            tx=b['data']
            if not valid_transaction(tx,keys): return False,f'Block {i}: invalid teacher signature or transaction'
            pair=(tx['student'],tx['course'])
            if pair in pairs or tx['id'] in ids: return False,f'Block {i}: duplicate grade or transaction'
            pairs.add(pair); ids.add(tx['id'])
        return True,'Valid'
    except Exception: return False,'Malformed chain'

class Ledger:
    def __init__(self, port, keys):
        self.keys=keys; self.lock=threading.RLock(); self.path=DATA/str(port)/'chain.json'
        self.chain=json.loads(self.path.read_text()) if self.path.exists() else [genesis()]
        if not self.path.exists(): self.save()
    def save(self):
        tmp=self.path.with_suffix('.tmp'); tmp.write_text(json.dumps(self.chain,indent=2)); os.replace(tmp,self.path)
    def snapshot(self):
        with self.lock: return copy.deepcopy(self.chain)
    def mine(self, tx):
        with self.lock:
            ok,reason=validate(self.chain,self.keys)
            if not ok: raise ValueError(reason+'; synchronize before publishing')
            if not valid_transaction(tx,self.keys): raise ValueError('Invalid teacher signature')
            if any((b['data']['student'],b['data']['course']) == (tx['student'],tx['course']) for b in self.chain[1:]): raise ValueError('Grade already published: replacement forbidden')
            b={'index':len(self.chain),'previous_hash':self.chain[-1]['hash'],'timestamp':time.time(),'nonce':0,'data':tx}
            while True:
                h=digest(b)
                if h.startswith('0'*DIFFICULTY): break
                b['nonce']+=1
            b['hash']=h; self.chain.append(b); self.save(); return copy.deepcopy(b)
    def adopt(self, candidate):
        with self.lock:
            ok,reason=validate(candidate,self.keys)
            if not ok: return False,'Rejected: '+reason
            current_ok,_=validate(self.chain,self.keys)
            rank=lambda c:(len(c),c[-1]['hash'])
            if not current_ok or rank(candidate)>rank(self.chain):
                self.chain=copy.deepcopy(candidate); self.save(); return True,'adopted'
            return False,'already current or lower rank'
    def tamper(self,index):
        with self.lock:
            if not 0<index<len(self.chain): raise ValueError('Select a non-genesis block')
            tx=self.chain[index]['data']; old=tx['encrypted_grade']; new=('A' if old[0]!='A' else 'B')+old[1:]
            tx['encrypted_grade']=new; self.save()
            return {'block':index,'before':old,'after':new,'stored_hash':self.chain[index]['hash'],'recomputed_hash':digest(self.chain[index]),'validation':validate(self.chain,self.keys)[1]}
