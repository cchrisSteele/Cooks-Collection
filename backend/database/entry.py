from uuid import uuid4
from .core import db
from . import ingredient,step
FIELDS={'bookId':'book_id','title':'title','subtitle':'subtitle','description':'description','category':'category','prepMinutes':'prep_minutes','cookMinutes':'cook_minutes','servings':'servings','imageUrl':'image_url','notes':'notes'}
def list_entries(uid,eid=None):
    where='b.owner_id=?'+(' AND e.entry_id=?' if eid else '')
    args=(uid,eid) if eid else (uid,)
    rows,ingredients,steps=db().batch([
        ('SELECT e.*, EXISTS(SELECT 1 FROM favorites f WHERE f.entry_id=e.entry_id AND f.user_id=?) AS favorite FROM entries e JOIN books b ON b.book_id=e.book_id WHERE '+where+' ORDER BY e.created_at DESC',(uid,*args)),
        ('SELECT i.* FROM ingredients i JOIN entries e ON e.entry_id=i.entry_id JOIN books b ON b.book_id=e.book_id WHERE '+where+' ORDER BY i.position',args),
        ('SELECT s.* FROM steps s JOIN entries e ON e.entry_id=s.entry_id JOIN books b ON b.book_id=e.book_id WHERE '+where+' ORDER BY s.position',args)])
    out=[]
    for r in rows:
        key=r['entry_id']; items=[{k:i[k] for k in ('quantity','unit','name')} for i in ingredients if i['entry_id']==key]
        out.append({'id':key,**{k:r[v] for k,v in FIELDS.items()},'createdAt':r['created_at'],'isFavorite':bool(r['favorite']),'ingredientItems':items,'ingredients':[' '.join(filter(None,[i['quantity'],i['unit'],i['name']])) for i in items],'instructions':[s['instruction'] for s in steps if s['entry_id']==key]})
    return out
def get(uid,eid):
    rows=list_entries(uid,eid); return rows[0] if rows else None
def save(uid,data,eid=None):
    key=eid or uuid4().hex
    vals=tuple(data[k] for k in FIELDS)
    if eid:
        stmts=[('UPDATE entries SET '+','.join(v+'=?' for v in FIELDS.values())+' WHERE entry_id=?',(*vals,key))]
    else:
        stmts=[('INSERT INTO entries(entry_id,'+','.join(FIELDS.values())+') VALUES('+','.join('?' for _ in range(len(vals)+1))+')',(key,*vals))]
    stmts+=ingredient.replace(key,data['ingredientItems'])+step.replace(key,data['instructions'])
    stmts.append(('DELETE FROM favorites WHERE user_id=? AND entry_id=?',(uid,key)))
    if data['isFavorite']: stmts.append(('INSERT INTO favorites VALUES(?,?)',(uid,key)))
    db().batch(stmts)
    return get(uid,key)
def delete(uid,eid): db().query('DELETE FROM entries WHERE entry_id=? AND book_id IN (SELECT book_id FROM books WHERE owner_id=?)',(eid,uid))
