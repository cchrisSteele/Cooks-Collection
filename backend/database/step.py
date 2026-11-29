from uuid import uuid4
def replace(entry_id,items):
    return [('DELETE FROM steps WHERE entry_id=?',(entry_id,))]+[('INSERT INTO steps VALUES(?,?,?,?)',(uuid4().hex,entry_id,i,x)) for i,x in enumerate(items)]
