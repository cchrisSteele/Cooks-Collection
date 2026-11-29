from uuid import uuid4
def replace(entry_id,items):
    return [('DELETE FROM ingredients WHERE entry_id=?',(entry_id,))]+[('INSERT INTO ingredients VALUES(?,?,?,?,?,?)',(uuid4().hex,entry_id,i,x['quantity'],x['unit'],x['name'])) for i,x in enumerate(items)]
