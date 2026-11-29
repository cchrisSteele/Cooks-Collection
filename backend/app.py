import os,re
from functools import wraps
from flask import Flask,request,jsonify,g,abort
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from database import user,book,entry
from database.core import db

app=Flask(__name__)
app.config['MAX_CONTENT_LENGTH']=256*1024
limiter=Limiter(get_remote_address,app=app,default_limits=[])
COOKIE='cc_session'
@app.before_request
def protect_origin():
    if request.method in ('POST','PATCH','DELETE'):
        origin=request.headers.get('Origin')
        allowed={os.getenv('APP_ORIGIN','http://localhost:5173'),request.host_url.rstrip('/')}
        if origin and origin not in allowed: abort(403,'Invalid origin')
        if request.headers.get('Sec-Fetch-Site')=='cross-site': abort(403,'Cross-site request blocked')
@app.errorhandler(400)
@app.errorhandler(401)
@app.errorhandler(403)
@app.errorhandler(404)
@app.errorhandler(409)
@app.errorhandler(413)
@app.errorhandler(429)
def error(e): return jsonify(message=e.description),e.code
@app.errorhandler(Exception)
def unexpected(e):
    from werkzeug.exceptions import HTTPException
    if isinstance(e,HTTPException): return jsonify(message=e.description),e.code
    app.logger.exception('Request failed')
    return jsonify(message='Unexpected server error.'),500

def auth(fn):
    @wraps(fn)
    def wrapped(*a,**kw):
        g.user=user.current(request.cookies.get(COOKIE))
        if not g.user: abort(401,'Sign in required')
        return fn(*a,**kw)
    return wrapped

def body():
    data=request.get_json(silent=True)
    if not isinstance(data,dict): abort(400,'Expected a JSON object')
    return data

def string(data,key,limit=500,default='',required=False):
    v=data.get(key,default)
    if not isinstance(v,str) or len(v)>limit or (required and not v.strip()): abort(400,'Invalid '+key)
    return v.strip()
def integer(data,key,default,lo,hi):
    v=data.get(key,default)
    if type(v)!=int or not lo<=v<=hi: abort(400,'Invalid '+key)
    return v

def signed(u):
    user.logout(request.cookies.get(COOKIE))
    response=jsonify(user=u)
    response.set_cookie(COOKIE,user.session(u['id']),httponly=True,secure=os.getenv('COOKIE_SECURE','0')=='1',samesite='Lax',max_age=604800)
    return response
@app.get('/api/auth/me')
def me(): return jsonify(user=user.current(request.cookies.get(COOKIE)))
@app.post('/api/auth/register')
@limiter.limit('5/minute')
def register():
    d=body(); name=string(d,'name',100,required=True); email=string(d,'email',254,required=True).lower(); password=d.get('password')
    if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',email) or not isinstance(password,str) or not 8<=len(password)<=128: abort(400,'Provide a valid email and password (8–128 characters).')
    if db().one('SELECT user_id FROM users WHERE email=?',(email,)): abort(409,'Email already registered')
    return signed(user.register(name,email,password))
@app.post('/api/auth/login')
@limiter.limit('10/minute')
def login():
    d=body(); password=d.get('password'); email=string(d,'email',254,required=True).lower()
    if not isinstance(password,str) or len(password)>128: abort(400,'Invalid password')
    u=user.login(email,password)
    if not u: abort(401,'Invalid email or password')
    return signed(u)
@app.post('/api/auth/logout')
def logout():
    user.logout(request.cookies.get(COOKIE)); r=jsonify(ok=True); r.delete_cookie(COOKIE); return r

def book_data(d): return {'title':string(d,'title',100,required=True),'description':string(d,'description',2000),'emoji':string(d,'emoji',32,'📖')}
@app.route('/api/books',methods=['GET','POST'])
@auth
def books():
    uid=g.user['id']
    if request.method=='GET': return jsonify(books=book.list_books(uid))
    return jsonify(book=book.create(uid,book_data(body()))),201
@app.route('/api/books/<bid>',methods=['GET','PATCH','DELETE'])
@auth
def one_book(bid):
    uid=g.user['id']; old=book.get(uid,bid)
    if not old: abort(404,'Book not found')
    if request.method=='DELETE': book.delete(uid,bid); return '',204
    if request.method=='PATCH': old=book.update(uid,bid,book_data({**old,**body()}))
    return jsonify(book=old)
def recipe_data(d,uid):
    result={k:string(d,k,n,default,required) for k,n,default,required in [('bookId',100,'',True),('title',100,'',True),('subtitle',200,'',False),('description',5000,'',False),('category',100,'Other',False),('imageUrl',2000,'',False),('notes',5000,'',False)]}
    if not book.get(uid,result['bookId']): abort(404,'Book not found')
    if result['imageUrl'] and not result['imageUrl'].startswith(('https://','http://')): abort(400,'Invalid image URL')
    for k,default,lo,hi in [('prepMinutes',0,0,9999),('cookMinutes',0,0,9999),('servings',1,1,1000)]: result[k]=integer(d,k,default,lo,hi)
    items=d.get('ingredientItems')
    if items is None:
        raw=d.get('ingredients',[])
        if not isinstance(raw,list): abort(400,'Invalid ingredients')
        items=[{'name':x} for x in raw]
    if not isinstance(items,list) or not 1<=len(items)<=200 or not all(isinstance(i,dict) for i in items): abort(400,'Add 1–200 ingredients')
    result['ingredientItems']=[{'name':string(i,'name',300,required=True),'quantity':string(i,'quantity',50),'unit':string(i,'unit',50)} for i in items]
    steps=d.get('instructions')
    if not isinstance(steps,list) or not 1<=len(steps)<=200: abort(400,'Add 1–200 steps')
    result['instructions']=[string({'step':s},'step',4000,required=True) for s in steps]
    favorite=d.get('isFavorite',False)
    if type(favorite)!=bool: abort(400,'Invalid favorite')
    result['isFavorite']=favorite
    return result
@app.route('/api/recipes',methods=['GET','POST'])
@auth
def recipes():
    uid=g.user['id']
    if request.method=='GET': return jsonify(recipes=entry.list_entries(uid))
    return jsonify(recipe=entry.save(uid,recipe_data(body(),uid))),201
@app.route('/api/recipes/<eid>',methods=['GET','PATCH','DELETE'])
@auth
def one_recipe(eid):
    uid=g.user['id']; old=entry.get(uid,eid)
    if not old: abort(404,'Recipe not found')
    if request.method=='DELETE': entry.delete(uid,eid); return '',204
    if request.method=='PATCH':
        changes=body(); merged={**old,**changes}
        if 'ingredients' in changes and 'ingredientItems' not in changes: merged.pop('ingredientItems',None)
        old=entry.save(uid,recipe_data(merged,uid),eid)
    return jsonify(recipe=old)
if __name__=='__main__': app.run(port=5000)
