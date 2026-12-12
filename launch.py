import subprocess, sys, time, os
from config import NODES
from crypto_utils import setup
if __name__=='__main__':
    setup(); children=[]
    try:
        for port in NODES:
            children.append(subprocess.Popen([sys.executable,'app.py','--port',str(port)]))
        time.sleep(1)
        for port in NODES:
            children.append(subprocess.Popen([sys.executable,'-m','streamlit','run','streamlit_app.py','--server.address','127.0.0.1','--server.port',str(port+3500),'--server.headless','true','--','--node',str(port)]))
        print('Open http://localhost:8501 through http://localhost:8505. Ctrl+C stops all.')
        while True:
            time.sleep(1)
            if any(p.poll() is not None for p in children): print('A server stopped. Use manual launch commands to restart it.'); break
    except KeyboardInterrupt: pass
    finally:
        for p in children:
            if p.poll() is None: p.terminate()
        for p in children:
            try: p.wait(timeout=5)
            except subprocess.TimeoutExpired: p.kill()
