import base64, json
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from config import DATA, NODES

def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False).encode()

def oaep():
    return padding.OAEP(mgf=padding.MGF1(hashes.SHA256()), algorithm=hashes.SHA256(), label=None)

def pss():
    return padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=padding.PSS.MAX_LENGTH)

def b64(raw): return base64.b64encode(raw).decode('ascii')
def unb64(text): return base64.b64decode(text, validate=True)

def setup():
    (DATA/'public').mkdir(parents=True, exist_ok=True)
    for port in NODES:
        folder = DATA/str(port); folder.mkdir(exist_ok=True)
        path = folder/'private.pem'; pub = DATA/'public'/f'{port}.pem'
        if not path.exists():
            if pub.exists() or (folder/'chain.json').exists():
                raise RuntimeError(f'Missing private key for {port}; restore it, do not regenerate.')
            key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
            path.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
            path.chmod(0o600)
        key = private(port)
        expected = key.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
        if pub.exists() and pub.read_bytes() != expected:
            raise RuntimeError(f'Public key mismatch for {port}')
        pub.write_bytes(expected)

def private(port):
    return serialization.load_pem_private_key((DATA/str(port)/'private.pem').read_bytes(), password=None)

def registry():
    return {p: serialization.load_pem_public_key((DATA/'public'/f'{p}.pem').read_bytes()) for p in NODES}

def encrypt_grade(grade, recipients, keys):
    secret = Fernet.generate_key()
    ciphertext = Fernet(secret).encrypt(canonical({'grade': grade})).decode()
    wrapped = {str(p): b64(keys[p].encrypt(secret, oaep())) for p in recipients}
    return ciphertext, wrapped

def decrypt_grade(tx, port, key):
    wrapped = tx['wrapped_keys'].get(str(port))
    if wrapped is None: raise PermissionError('No encrypted key for this actor')
    secret = key.decrypt(unb64(wrapped), oaep())
    return json.loads(Fernet(secret).decrypt(tx['encrypted_grade']))['grade']

def sign(tx, key): return b64(key.sign(canonical(tx), pss(), hashes.SHA256()))

def verify(tx, key):
    try:
        payload = {k:v for k,v in tx.items() if k != 'signature'}
        key.verify(unb64(tx['signature']), canonical(payload), pss(), hashes.SHA256())
        return True
    except Exception: return False
