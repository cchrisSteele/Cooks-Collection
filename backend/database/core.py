"""Shared SQLite/Turso operations. Remote writes use an atomic Hrana batch."""
import os, sqlite3, json, urllib.request
from pathlib import Path
from contextlib import closing
from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parents[2] / '.env')

class Database:
    def __init__(self):
        self.url = os.getenv('DB_URL', '').strip()
        self.token = os.getenv('DB_TOKEN', '').strip()
        self.local = os.getenv('LOCAL_DB_PATH', '')
        if not self.local and not (self.url and self.token):
            raise RuntimeError('Set DB_URL and DB_TOKEN, or explicitly set LOCAL_DB_PATH for development.')
    def batch(self, statements):
        if self.local:
            with closing(sqlite3.connect(self.local)) as conn:
                conn.row_factory = sqlite3.Row
                conn.execute('PRAGMA foreign_keys=ON')
                with conn:
                    return [ [dict(r) for r in conn.execute(sql, args).fetchall()] for sql,args in statements ]
        def arg(v):
            if v is None: return {'type':'null'}
            if isinstance(v,int): return {'type':'integer','value':str(v)}
            if isinstance(v,float): return {'type':'float','value':v}
            return {'type':'text','value':str(v)}
        steps=[{'stmt':{'sql':'PRAGMA foreign_keys=ON'}},{'condition':{'type':'ok','step':0},'stmt':{'sql':'BEGIN IMMEDIATE'}}]
        for sql,args in statements:
            steps.append({'condition':{'type':'ok','step':len(steps)-1},'stmt':{'sql':sql,'args':[arg(v) for v in args]}})
        steps.append({'condition':{'type':'ok','step':len(steps)-1},'stmt':{'sql':'COMMIT'}})
        steps.append({'condition':{'type':'not','cond':{'type':'ok','step':len(steps)-1}},'stmt':{'sql':'ROLLBACK'}})
        url=self.url.replace('libsql://','https://',1).rstrip('/')+'/v2/pipeline'
        if not url.startswith('https://'): raise RuntimeError('DB_URL must use HTTPS or libsql.')
        req=urllib.request.Request(url,data=json.dumps({'requests':[{'type':'batch','batch':{'steps':steps}},{'type':'close'}]}).encode(),headers={'Authorization':'Bearer '+self.token,'Content-Type':'application/json'})
        with urllib.request.urlopen(req,timeout=20) as response: result=json.load(response)['results'][0]
        if result['type']!='ok': raise RuntimeError('Database request failed')
        batch=result['response']['result']
        if any(batch['step_errors']): raise RuntimeError('Database transaction failed')
        def decode(v):
            return int(v['value']) if v['type']=='integer' else v.get('value')
        return [[dict(zip([c['name'] for c in r['cols']],map(decode,row))) for row in r['rows']] for r in batch['step_results'][2:2+len(statements)]]
    def query(self,sql,args=()): return self.batch([(sql,args)])[0]
    def one(self,sql,args=()):
        rows=self.query(sql,args)
        return rows[0] if rows else None

def db(): return Database()
