from uuid import uuid4
from .core import db
SELECT='SELECT book_id AS id,title,description,emoji,created_at AS createdAt FROM books WHERE owner_id=?'
def list_books(uid): return db().query(SELECT+' ORDER BY created_at DESC',(uid,))
def get(uid,bid): return db().one(SELECT+' AND book_id=?',(uid,bid))
def create(uid,data):
    bid=uuid4().hex
    db().query('INSERT INTO books(book_id,owner_id,title,description,emoji) VALUES(?,?,?,?,?)',(bid,uid,data['title'],data['description'],data['emoji']))
    return get(uid,bid)
def update(uid,bid,data):
    db().query('UPDATE books SET title=?,description=?,emoji=? WHERE owner_id=? AND book_id=?',(data['title'],data['description'],data['emoji'],uid,bid))
    return get(uid,bid)
def delete(uid,bid): db().query('DELETE FROM books WHERE owner_id=? AND book_id=?',(uid,bid))
