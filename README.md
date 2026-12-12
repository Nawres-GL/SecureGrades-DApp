# SecureGrades — Practical blockchain exam

## Windows setup (PowerShell)
Extract the ZIP and open this folder in VS Code. Stop old SecureVote servers if they use these ports.

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
powershell -ExecutionPolicy Bypass -File .\launch_all.ps1
```

The launcher opens independent terminals so one node can be stopped without stopping its peers. Alternatively run `python launch.py` inside an activated environment for a single-terminal demo (stopping it stops all servers; use the separate terminals for availability testing).

| Actor | API | Interface |
|---|---|---|
| Teacher | 5001 | http://localhost:8501 |
| Nawres Ben Yahia (student) | 5002 | http://localhost:8502 |
| Sami Demo (student) | 5003 | http://localhost:8503 |
| Registrar | 5004 | http://localhost:8504 |
| Dean | 5005 | http://localhost:8505 |

Verify the full name in config.py before setup. Manual launch: `python setup_keys.py`, then `python app.py --port 5001` through `5005` in separate terminals; launch each UI separately with `python -m streamlit run streamlit_app.py --server.address 127.0.0.1 --server.port 8501 -- --node 5001` (adjust both ports). Use the venv interpreter for each command.

## Required evidence (screenshots only in final PDF/Word)
Keep Windows taskbar clock and date visible on **every** screenshot (exit fullscreen; use Win+PrtScn or a full-desktop capture). The app also shows local date/time. Do not submit this README instead of screenshots.

1. Teacher (8501): publish 14/20 for Nawres, Blockchain. Publish a second grade for Sami (e.g. 17/20). Refresh state. Attempt duplicate publication for Nawres/Blockchain; expect rejection. Optional screenshot of the rejection.
2. Confidentiality: Registrar (8504), Grade records: capture Block #1 with 14/20 and ciphertext. Other student (8503), Grade records: capture the same block with grade unreadable and same ciphertext. Dean (8505): capture student/course metadata without value. Optionally capture Nawres and teacher authorized views. Use fictional grades only.
3. Integrity: on 8503, Integrity laboratory, select block 1. Verify original and modified signature; expect true/false. Tick confirmation and click Modify encrypted data in local block. Capture before/after ciphertext, different stored/recomputed hashes, and MODIFICATION DETECTED. This modifies the actual persisted local ledger, not just a copy. Other nodes retain their valid copies. Click Repair from valid peers and Refresh state afterward.
4. Availability: stop ONLY backend 5005 (Ctrl+C in its API terminal). Teacher publishes a new, distinct grade, e.g. Nawres / Data Science / 16. Capture Network & consensus on teacher with Dean offline and remaining nodes valid with the new block. Restart backend in its terminal: `.\venv\Scripts\python.exe app.py --port 5005`. On 8505, Refresh state then Network & consensus, optionally capture its outdated chain before syncing. Click Synchronize peers and capture all five online with equal chain lengths and tip hashes. Refresh state if counters are stale.
5. Assemble actual screenshots into a Word/PDF file. Include the source code and screenshots PDF/Word in LASTNAME_Firstname.zip, e.g. BEN_YAHIA_Nawres.zip (verify the required spelling). Do not include venv, data/private keys or real student records.

## Implementation
- `app.py`: standard-library threaded HTTP REST server (no Flask dependency).
- `streamlit_app.py`: same interface, configured per actor, with role-aware pages and a local clock.
- `crypto_utils.py`: Fernet per-record encryption, RSA-OAEP key wrapping, RSA-PSS signatures and key setup.
- `blockchain.py`: SHA-256, difficulty 4, immutable student/course pair, signature validation, deterministic genesis, atomic JSON persistence, longest valid chain and tampering experiment.
- `config.py`: actor names, course list and network ports.
- `tests/test_network.py`: live five-node integration test using temporary keys and storage. Stop all running APIs before running `python -m unittest discover -s tests -v`.

## Scope and limitations
Local educational demo only. Actor identity is fixed by node port, not authenticated browser users. Anyone with access to this computer can open an authorized node or read its private-key file; run under trusted local conditions, never expose ports to the network. Metadata is public on the replicated ledger. The teacher is trusted to publish legitimate grades; peers verify signatures and uniqueness, not the encrypted grade's semantic correctness. No production identity management, TLS, OS isolation, or Byzantine fault tolerance. A single teacher must be online to publish; reader nodes remain available independently. The intentionally exposed local tamper endpoint is only for this exam demonstration. Longest-chain consensus is not absolute finality under malicious forks. The test suite verifies the HTTP backend; live Streamlit rendering is not tested here.
