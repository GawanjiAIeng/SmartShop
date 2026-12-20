"""EKT SmartShop local MVP; only Python standard library required."""
import json, os, sqlite3, threading, uuid, time, re
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse, parse_qs
from engine import PRODUCTS, BY_ID, rank, quantity, category, alternatives, find_product, is_cart_request, is_confirmation, is_rejection, money
ROOT=Path(__file__).resolve().parent
DB=ROOT/'data'/'demo.sqlite3'
LOCK=threading.RLock()
def conn():
    db=sqlite3.connect(DB,timeout=10)
    db.execute('PRAGMA journal_mode=WAL')
    db.execute('CREATE TABLE IF NOT EXISTS carts (session TEXT NOT NULL, product TEXT NOT NULL, qty INTEGER NOT NULL, PRIMARY KEY(session,product))')
    db.execute('CREATE TABLE IF NOT EXISTS pending (session TEXT PRIMARY KEY, product TEXT NOT NULL, qty INTEGER NOT NULL, token TEXT NOT NULL, created REAL NOT NULL)')
    return db
def clean_sid(v):return v if isinstance(v,str) and re.fullmatch('[a-f0-9-]{16,80}',v) else None
def cart(sid):
    with conn() as db:
        rows=db.execute('SELECT product,qty FROM carts WHERE session=?',(sid,)).fetchall()
    items=[{'product':BY_ID[pid],'qty':qty,'subtotal':round(BY_ID[pid]['price']*qty)} for pid,qty in rows if pid in BY_ID]
    return {'items':items,'count':sum(x['qty'] for x in items),'total':sum(x['subtotal'] for x in items)}
def pending_for(sid):
    with conn() as db:
        row=db.execute('SELECT product,qty,token,created FROM pending WHERE session=?',(sid,)).fetchone()
        if not row:return None
        if time.time()-row[3]>600:
            db.execute('DELETE FROM pending WHERE session=?',(sid,));return None
    return {'product':BY_ID[row[0]],'qty':row[1],'token':row[2]}
def set_pending(sid,pid,qty):
    token=uuid.uuid4().hex
    with LOCK,conn() as db:
        db.execute('INSERT OR REPLACE INTO pending VALUES (?,?,?,?,?)',(sid,pid,qty,token,time.time()))
    return token
def chat(sid,message,selected=None):
    start=time.perf_counter(); msg=message.strip()[:1200]
    if not msg:return {'reply':'Tell me what you are looking for — for example, “I need a 20-meter electrical cable.”','products':[],'intent':'help'}
    old=pending_for(sid)
    if old and is_confirmation(msg):
        return {'reply':f'Great! Please press **Confirm add to cart** for {old["qty"]} {old["product"]["unit"]} of {old["product"]["name"]}. This final action requires your explicit click.','products':[old['product']],'pending':old,'intent':'confirmation_required','latency_ms':round((time.perf_counter()-start)*1000,2)}
    if old and is_rejection(msg):
        with conn() as db:db.execute('DELETE FROM pending WHERE session=?',(sid,))
        return {'reply':'No problem — nothing was added. Want to explore another product?','products':[],'intent':'cancelled','latency_ms':round((time.perf_counter()-start)*1000,2)}
    p=BY_ID.get(selected) if selected in BY_ID else find_product(msg)
    candidates=([p] if p else rank(msg))
    q,unit=quantity(msg)
    t=msg.lower()
    # cart actions only prepare a proposal: the dedicated confirm endpoint is the only mutation path.
    if is_cart_request(msg):
        if not p and candidates:p=candidates[0]
        if not p:
            return {'reply':'Which product should I prepare for your cart? Select an item in the catalog or mention its product code.','products':[],'intent':'clarify','latency_ms':round((time.perf_counter()-start)*1000,2)}
        if not p['stock']:
            return {'reply':f'{p["name"]} is out of stock in this **demo** inventory. Here are in-stock alternatives.','products':alternatives(p),'intent':'out_of_stock','latency_ms':round((time.perf_counter()-start)*1000,2)}
        if unit=='m' and p['unit']!='m':q=1
        if unit=='pcs' and p['unit']=='m':q=1
        q=min(max(q,1),p['stock']);tok=set_pending(sid,p['id'],q)
        return {'reply':f'Before I add anything: **{q} {p["unit"]} × {p["name"]}**, estimated total **{money(q*p["price"])}**. Nothing has been added yet. Please confirm or cancel below.','products':[p],'pending':{'product':p,'qty':q,'token':tok},'intent':'awaiting_explicit_confirmation','latency_ms':round((time.perf_counter()-start)*1000,2)}
    if p and ('spec' in t or 'характер' in t or 'специфик' in t or 'сипат' in t):
        return {'reply':'Here are the catalog specifications for **'+p['name']+'**. These are demo product details; verify suitability with a qualified electrician.','products':[p],'intent':'specifications','latency_ms':round((time.perf_counter()-start)*1000,2)}
    if p and any(x in t for x in ['alternative','similar','instead','аналог','замен','ұқсас']):
        return {'reply':f'Here are some available alternatives to **{p["name"]}** in the demo catalog. Check technical compatibility before substituting.','products':alternatives(p),'intent':'alternatives','latency_ms':round((time.perf_counter()-start)*1000,2)}
    if p and any(x in t for x in ['stock','available','налич','склад','бар ма']):
        return {'reply':f'**{p["name"]}**: {p["stock"]} {p["unit"]} in **fictional demo stock**.'+(' I can show in-stock alternatives.' if not p['stock'] else ''),'products':[p] if p['stock'] else alternatives(p),'intent':'stock','latency_ms':round((time.perf_counter()-start)*1000,2)}
    if not candidates:
        return {'reply':'I can help with cables, lighting, circuit breakers, sockets, installation supplies, and tools. What type of product and specifications do you need?','products':[],'intent':'clarify','latency_ms':round((time.perf_counter()-start)*1000,2)}
    if len(candidates)==1 and not candidates[0]['stock']:
        candidates=alternatives(candidates[0]); intro='That item is out of stock in our demo catalog. Here are alternatives.'
    else:
        intro=f'I found **{len(candidates[:3])} suitable options** in our demo catalog.'
        if unit=='m':intro+=f' For **{q} meters**, prices below are per meter, and the estimated cost will depend on which cable you choose.'
        if any(x in t for x in ['stock','available','налич','есть','бар ма']):intro+=' The stock labels are simulated, not live ekt.kz inventory.'
    intro+=' Select a product to see the full specifications or ask me to prepare it for your cart. I will never add an item without your final confirmation.'
    return {'reply':intro,'products':candidates[:3],'intent':'product_search','latency_ms':round((time.perf_counter()-start)*1000,2),'suggested_qty':q if unit=='m' else 1}
def confirm(sid,token):
    with LOCK,conn() as db:
        row=db.execute('SELECT product,qty,token,created FROM pending WHERE session=?',(sid,)).fetchone()
        if not row or row[2]!=token or time.time()-row[3]>600:return None,'Confirmation expired or invalid. Ask the assistant to prepare the item again.'
        pid,qty=row[0],row[1];p=BY_ID[pid]
        current=db.execute('SELECT qty FROM carts WHERE session=? AND product=?',(sid,pid)).fetchone()
        if (current[0] if current else 0)+qty>p['stock']:return None,'Not enough demo stock for this quantity.'
        db.execute('INSERT INTO carts(session,product,qty) VALUES(?,?,?) ON CONFLICT(session,product) DO UPDATE SET qty=qty+excluded.qty',(sid,pid,qty))
        db.execute('DELETE FROM pending WHERE session=?',(sid,))
    return {'message':f'Added {qty} {p["unit"]} of {p["name"]} to your local demo cart.','cart':cart(sid)},None
class Handler(BaseHTTPRequestHandler):
    def log_message(self,fmt,*args):pass
    def send(self,code,data):
        buf=json.dumps(data,ensure_ascii=False).encode('utf-8');self.send_response(code)
        self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Content-Length',str(len(buf)))
        self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.end_headers();self.wfile.write(buf)
    def do_GET(self):
        path=urlparse(self.path).path
        if path=='/':path='/index.html'
        if path.startswith('/api/'):
            q=parse_qs(urlparse(self.path).query)
            if path=='/api/products':
                term=q.get('q',[''])[0][:120];cat=q.get('category',['All'])[0]
                data=(rank(term,len(PRODUCTS)) if term else PRODUCTS)
                if cat!='All':data=[p for p in data if p['category']==cat]
                return self.send(200,{'products':data,'total':len(data)})
            if path=='/api/stats':return self.send(200,{'products':len(PRODUCTS),'in_stock':sum(p['stock']>0 for p in PRODUCTS),'categories':6})
            if path=='/api/cart':
                sid=clean_sid(q.get('session',[''])[0]);return self.send(200,cart(sid) if sid else {'items':[],'count':0,'total':0})
            return self.send(404,{'error':'Unknown endpoint'})
        if path not in ('/index.html','/app.js','/style.css'):return self.send(404,{'error':'Not found'})
        fp=ROOT/'web'/path[1:]
        raw=fp.read_bytes();typ='text/html' if path.endswith('.html') else 'text/css' if path.endswith('.css') else 'application/javascript'
        self.send_response(200);self.send_header('Content-Type',typ+'; charset=utf-8');self.send_header('Content-Length',str(len(raw)));self.send_header('X-Content-Type-Options','nosniff');self.end_headers();self.wfile.write(raw)
    def do_POST(self):
        path=urlparse(self.path).path
        if path not in ('/api/chat','/api/confirm','/api/cart/remove','/api/cart/clear','/api/cancel'):return self.send(404,{'error':'Not found'})
        try:
            size=int(self.headers.get('Content-Length','0'))
            if size<1 or size>12000:return self.send(400,{'error':'Invalid request size'})
            body=json.loads(self.rfile.read(size));sid=clean_sid(body.get('session'))
            if not sid:return self.send(400,{'error':'Invalid session'})
            if path=='/api/chat':return self.send(200,chat(sid,str(body.get('message','')),body.get('product_id')))
            if path=='/api/confirm':
                output,err=confirm(sid,str(body.get('token','')))
                return self.send(409 if err else 200,{'error':err} if err else output)
            if path=='/api/cancel':
                with conn() as db:db.execute('DELETE FROM pending WHERE session=?',(sid,))
                return self.send(200,{'message':'Pending cart addition cancelled.'})
            if path=='/api/cart/remove':
                pid=str(body.get('product_id',''))
                with conn() as db:db.execute('DELETE FROM carts WHERE session=? AND product=?',(sid,pid))
                return self.send(200,cart(sid))
            if path=='/api/cart/clear':
                with conn() as db:db.execute('DELETE FROM carts WHERE session=?',(sid,))
                return self.send(200,cart(sid))
        except (ValueError,TypeError,KeyError,json.JSONDecodeError) as e:return self.send(400,{'error':'Invalid request'})
        except Exception as e:
            print('Server error:',repr(e));return self.send(500,{'error':'Internal server error'})
def main():
    DB.parent.mkdir(exist_ok=True);conn().close()
    host=os.environ.get('EKT_HOST','127.0.0.1');port=int(os.environ.get('EKT_PORT','8000'))
    print('\n  EKT SMARTSHOP  |  AI Shopping Assistant MVP\n  Open: http://127.0.0.1:%s\n  Press CTRL+C to stop\n'%port,flush=True)
    ThreadingHTTPServer((host,port),Handler).serve_forever()
if __name__=='__main__':main()
