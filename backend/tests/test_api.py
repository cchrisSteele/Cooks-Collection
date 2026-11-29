import os,tempfile,unittest,sqlite3
from pathlib import Path
from app import app
class ApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); os.environ['LOCAL_DB_PATH']=str(Path(self.tmp.name)/'test.sqlite')
        with sqlite3.connect(os.environ['LOCAL_DB_PATH']) as conn: conn.executescript((Path(__file__).parents[1]/'migrations/001_initial.sql').read_text(encoding='utf-8'))
        app.config.update(TESTING=True,RATELIMIT_ENABLED=False)
        self.client=app.test_client()
    def tearDown(self): self.tmp.cleanup(); os.environ.pop('LOCAL_DB_PATH',None)
    def test_recipe_lifecycle(self):
        c=self.client
        self.assertEqual(c.get('/api/books').status_code,401)
        self.assertEqual(c.post('/api/auth/register',json={'name':'Cook','email':'cook@example.com','password':'test-password'}).status_code,200)
        b=c.post('/api/books',json={'title':'Dinner'}).json['book']['id']
        r=c.post('/api/recipes',json={'bookId':b,'title':'Soup','subtitle':'Easy','ingredientItems':[{'quantity':'1/2','unit':'cup','name':'rice'}],'instructions':['Simmer.']})
        self.assertEqual(r.status_code,201); rid=r.json['recipe']['id']
        r=c.patch('/api/recipes/'+rid,json={'isFavorite':True}); self.assertTrue(r.json['recipe']['isFavorite']); self.assertEqual(r.json['recipe']['ingredientItems'][0]['quantity'],'1/2')
        other=app.test_client(); other.post('/api/auth/register',json={'name':'Other','email':'other@example.com','password':'test-password'})
        self.assertEqual(other.get('/api/recipes/'+rid).status_code,404)
        self.assertEqual(other.delete('/api/books/'+b).status_code,404)
        self.assertEqual(c.delete('/api/books/'+b).status_code,204); self.assertEqual(c.get('/api/recipes').json['recipes'],[])
        c.post('/api/auth/logout'); self.assertEqual(c.get('/api/books').status_code,401)
if __name__=='__main__': unittest.main()
