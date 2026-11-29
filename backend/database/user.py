from uuid import uuid4
from werkzeug.security import generate_password_hash, check_password_hash
from .core import db
import secrets, hashlib, time

def public(row): return {'id':row['user_id'],'name':row['name'],'email':row['email']}
def register(name,email,password):
    uid=uuid4().hex
    db().query('INSERT INTO users(user_id,name,email,password_hash) VALUES(?,?,?,?)',(uid,name,email,generate_password_hash(password)))
    return {'id':uid,'name':name,'email':email}
def login(email,password):
    row=db().one('SELECT * FROM users WHERE email=?',(email,))
    return public(row) if row and check_password_hash(row['password_hash'],password) else None
def digest(token): return hashlib.sha256(token.encode()).hexdigest()
def session(uid):
    token=secrets.token_urlsafe(32)
    db().batch([('DELETE FROM sessions WHERE expires_at<=?',(int(time.time()),)),('INSERT INTO sessions VALUES(?,?,?)',(digest(token),uid,int(time.time())+604800))])
    return token
def current(token):
    if not token: return None
    row=db().one('SELECT u.* FROM users u JOIN sessions s ON u.user_id=s.user_id WHERE s.session_hash=? AND s.expires_at>?',(digest(token),int(time.time())))
    return public(row) if row else None
def logout(token):
    if token: db().query('DELETE FROM sessions WHERE session_hash=?',(digest(token),))
