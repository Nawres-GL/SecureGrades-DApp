"""Live integration test; uses temporary keys and five localhost ports. Stop app first."""
import os, pathlib, subprocess, sys, tempfile, time, unittest, copy
import requests
ROOT=pathlib.Path(__file__).resolve().parents[1]
class NetworkTest(unittest.TestCase):
    def test_end_to_end(self):
        with tempfile.TemporaryDirectory() as directory:
            env={**os.environ,'SECUREGRADES_DATA':directory}; procs={}
            def start(p):
                procs[p]=subprocess.Popen([sys.executable,'app.py','--port',str(p)],cwd=ROOT,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                for _ in range(60):
                    if procs[p].poll() is not None: self.fail(f'Node {p} exited; check ports')
                    try:
                        if get(p,'/status')['port']==p:return
                    except requests.RequestException:pass
                    time.sleep(.1)
                self.fail('Node did not start')
            def stop(p): procs[p].terminate(); procs[p].wait(timeout=5)
            def get(p,path): return requests.get(f'http://127.0.0.1:{p}{path}',timeout=5).json()
            def post(p,path,body): return requests.post(f'http://127.0.0.1:{p}{path}',json=body,timeout=120)
            try:
                subprocess.run([sys.executable,'setup_keys.py'],cwd=ROOT,env=env,check=True)
                for p in range(5001,5006):start(p)
                ballot={'student':5002,'course':'Blockchain','grade':14}
                self.assertEqual(post(5003,'/publish',ballot).status_code,403)
                r=post(5001,'/publish',ballot); self.assertEqual(r.status_code,200,r.text)
                block=r.json()['block']; self.assertTrue(block['hash'].startswith('0000'))
                for p in (5001,5002,5004): self.assertEqual(get(p,'/records')[0]['grade'],14)
                for p in (5003,5005): self.assertNotIn('grade',get(p,'/records')[0])
                self.assertEqual(post(5001,'/publish',ballot).status_code,400)
                self.assertEqual(post(5003,'/verify',{'index':1}).json(),{'original_signature_valid':True,'modified_signature_valid':False})
                forged=copy.deepcopy(get(5001,'/chain')['chain']); forged[1]['data']['sender']=5003
                from blockchain import digest
                forged[1]['nonce']=0
                while not digest(forged[1]).startswith('0000'): forged[1]['nonce']+=1
                forged[1]['hash']=digest(forged[1])
                self.assertEqual(post(5004,'/receive',{'chain':forged}).status_code,400)
                self.assertEqual(post(5003,'/tamper',{'index':1}).status_code,200)
                self.assertFalse(get(5003,'/status')['valid'])
                self.assertTrue(post(5003,'/sync',{}).json()['status']['valid'])
                stop(5005)
                r=post(5001,'/publish',{'student':5003,'course':'Blockchain','grade':17}); self.assertEqual(r.status_code,200,r.text)
                self.assertEqual(get(5004,'/status')['blocks'],3)
                start(5005); self.assertEqual(get(5005,'/status')['blocks'],2)
                self.assertTrue(post(5005,'/sync',{}).json()['status']['valid'])
                statuses=[get(p,'/status') for p in range(5001,5006)]
                self.assertTrue(all(s['valid'] and s['blocks']==3 for s in statuses)); self.assertEqual(len({s['tip'] for s in statuses}),1)
                self.assertEqual(get(5003,'/records')[1]['grade'],17)
            finally:
                for p,proc in procs.items():
                    if proc.poll() is None:stop(p)
if __name__=='__main__': unittest.main()
