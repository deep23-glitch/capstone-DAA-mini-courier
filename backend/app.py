import os, sqlite3, uuid, csv, io, re, math, time
from datetime import date, datetime, timedelta
from functools import wraps
import requests
from flask import Flask, request, jsonify, session, g, Response
from werkzeug.security import generate_password_hash, check_password_hash
import config
from capstone import benchmark as cap_benchmark
from capstone.datasets import sample as cap_sample, generate as cap_generate
from capstone.models import Parcel, Graph
from capstone.planner import plan as cap_plan

app = Flask(__name__)
app.secret_key = config.SECRET_KEY
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax')
STATUSES = ['Booked','Picked up','In transit','Out for delivery','Delivered','Delayed']
def db():
    if 'db' not in g:
        g.db = sqlite3.connect(config.DATABASE, timeout=10); g.db.row_factory=sqlite3.Row
        g.db.execute('PRAGMA foreign_keys=ON')
    return g.db
@app.teardown_appcontext
def close(e):
    if 'db' in g: g.db.close()
def rows(query, args=()): return [dict(x) for x in db().execute(query,args).fetchall()]
def one(query,args=()):
    r=db().execute(query,args).fetchone(); return dict(r) if r else None
def auth(f):
    @wraps(f)
    def wrapper(*a,**kw):
        if not session.get('user_id'): return jsonify(error='Please sign in first.'),401
        return f(*a,**kw)
    return wrapper
def admin(f):
    @wraps(f)
    def wrapper(*a,**kw):
        if session.get('role') != 'admin': return jsonify(error='Admin access required.'),403
        return f(*a,**kw)
    return wrapper
@app.errorhandler(sqlite3.IntegrityError)
def integrity(e): return jsonify(error='This record is in use or contains duplicate or invalid values.'),400
@app.errorhandler(400)
def bad(e): return jsonify(error=str(e.description)),400

def init():
    os.makedirs(os.path.dirname(config.DATABASE),exist_ok=True)
    with app.app_context():
        d=db(); d.executescript('''
        CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT NOT NULL, username TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('admin','staff')));
        CREATE TABLE IF NOT EXISTS customers(id INTEGER PRIMARY KEY,name TEXT NOT NULL, email TEXT NOT NULL, phone TEXT NOT NULL,address TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS delivery_agents(id INTEGER PRIMARY KEY,name TEXT NOT NULL,phone TEXT NOT NULL,vehicle TEXT NOT NULL,status TEXT NOT NULL CHECK(status IN ('Active','Off duty')),created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS couriers(id INTEGER PRIMARY KEY, tracking_id TEXT UNIQUE NOT NULL,sender_id INTEGER NOT NULL REFERENCES customers(id) ON DELETE RESTRICT,receiver_name TEXT NOT NULL,receiver_phone TEXT NOT NULL,destination TEXT NOT NULL,pickup TEXT NOT NULL,weight REAL NOT NULL CHECK(weight>0),category TEXT NOT NULL,charge REAL NOT NULL CHECK(charge>=0),booking_date TEXT NOT NULL,expected_date TEXT NOT NULL,status TEXT NOT NULL,agent_id INTEGER REFERENCES delivery_agents(id) ON DELETE SET NULL,created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS shipment_status_history(id INTEGER PRIMARY KEY,courier_id INTEGER NOT NULL REFERENCES couriers(id) ON DELETE CASCADE,status TEXT NOT NULL,note TEXT NOT NULL DEFAULT '',created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS delivery_routes(id INTEGER PRIMARY KEY,name TEXT NOT NULL,agent_id INTEGER REFERENCES delivery_agents(id) ON DELETE SET NULL,distance_km REAL,duration_min REAL,geometry TEXT,created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS route_stops(id INTEGER PRIMARY KEY,route_id INTEGER NOT NULL REFERENCES delivery_routes(id) ON DELETE CASCADE,position INTEGER NOT NULL,label TEXT NOT NULL,lat REAL NOT NULL,lng REAL NOT NULL);
        CREATE INDEX IF NOT EXISTS idx_courier_status ON couriers(status); CREATE INDEX IF NOT EXISTS idx_courier_tracking ON couriers(tracking_id); CREATE INDEX IF NOT EXISTS idx_history_courier ON shipment_status_history(courier_id); CREATE INDEX IF NOT EXISTS idx_stops_route ON route_stops(route_id,position);
        ''')
        if 'route_id' not in [c[1] for c in d.execute('PRAGMA table_info(couriers)')]:
            d.execute('ALTER TABLE couriers ADD COLUMN route_id INTEGER REFERENCES delivery_routes(id) ON DELETE SET NULL')
        if not d.execute('SELECT 1 FROM users LIMIT 1').fetchone():
            d.executemany('INSERT INTO users(name,username,password_hash,role) VALUES(?,?,?,?)', [('Alex Morgan','admin',generate_password_hash('admin123'),'admin'),('Sam Taylor','staff',generate_password_hash('staff123'),'staff')])
            d.executemany('INSERT INTO customers(name,email,phone,address) VALUES(?,?,?,?)',[('Olivia Rhye','olivia@example.com','+1 415 555 0120','145 Market St, San Francisco'),('Phoenix Baker','phoenix@example.com','+1 415 555 0134','800 Mission St, San Francisco'),('Lana Steiner','lana@example.com','+1 415 555 0148','210 King St, San Francisco'),('Demi Wilkinson','demi@example.com','+1 415 555 0172','275 Brannan St, San Francisco')])
            d.executemany('INSERT INTO delivery_agents(name,phone,vehicle,status) VALUES(?,?,?,?)',[('Marcus Chen','+1 415 555 0101','Van · FL-104','Active'),('Sarah Miller','+1 415 555 0102','Van · FL-108','Active'),('James Wilson','+1 415 555 0103','Bike · FL-203','Off duty')])
            today=date.today(); samples=[('FL-829401',1,'Emma Wilson','+1 415 555 0191','Palo Alto, CA','San Francisco, CA',2.4,'Electronics',24.5,'In transit',1),('FL-829402',2,'Noah Davis','+1 415 555 0192','Oakland, CA','San Francisco, CA',1.2,'Documents',15,'Out for delivery',2),('FL-829403',3,'Mia Thompson','+1 415 555 0193','Berkeley, CA','San Francisco, CA',4.8,'Clothing',32,'Delivered',1),('FL-829404',4,'Liam Johnson','+1 415 555 0194','San Mateo, CA','San Francisco, CA',0.8,'Documents',12,'Booked',None),('FL-829405',1,'Ava Rodriguez','+1 415 555 0195','Daly City, CA','San Francisco, CA',3.5,'General',22,'Picked up',2),('FL-829406',2,'Ethan Lee','+1 415 555 0196','Redwood City, CA','San Francisco, CA',5.1,'Electronics',38,'Delayed',1)]
            for i,s in enumerate(samples):
                tracking,sender,receiver,phone,dest,pickup,weight,cat,charge,status,agent=s
                cur=d.execute('INSERT INTO couriers(tracking_id,sender_id,receiver_name,receiver_phone,destination,pickup,weight,category,charge,booking_date,expected_date,status,agent_id) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',(tracking,sender,receiver,phone,dest,pickup,weight,cat,charge,str(today-timedelta(days=i)),str(today+timedelta(days=2-i)),status,agent))
                d.execute('INSERT INTO shipment_status_history(courier_id,status,note) VALUES(?,?,?)',(cur.lastrowid,status,'Demo shipment created'))
        d.commit()
@app.post('/api/login')
def login():
    x=request.get_json(silent=True) or {}; user=one('SELECT * FROM users WHERE username=?',(str(x.get('username','')).strip(),))
    if not user or not check_password_hash(user['password_hash'],str(x.get('password',''))): return jsonify(error='Invalid username or password.'),401
    session.clear(); session.update(user_id=user['id'],role=user['role']); return jsonify(user={k:user[k] for k in ('id','name','username','role')})
@app.post('/api/logout')
def logout(): session.clear(); return jsonify(ok=True)
@app.get('/api/me')
@auth
def me(): return jsonify(user=one('SELECT id,name,username,role FROM users WHERE id=?',(session['user_id'],)))
@app.post('/api/password')
@auth
def password():
    x=request.get_json(silent=True) or {}; user=one('SELECT * FROM users WHERE id=?',(session['user_id'],))
    if not check_password_hash(user['password_hash'],str(x.get('current',''))): return jsonify(error='Current password is incorrect.'),400
    if len(str(x.get('new',''))) < 8: return jsonify(error='New password must be at least 8 characters.'),400
    db().execute('UPDATE users SET password_hash=? WHERE id=?',(generate_password_hash(x['new']),user['id'])); db().commit(); return jsonify(ok=True)

def required(x, fields):
    missing=[f for f in fields if x.get(f) is None or not str(x.get(f)).strip()]
    if missing: raise ValueError('Required: '+', '.join(missing).replace('_',' '))
def valid_date(v):
    try: date.fromisoformat(v); return True
    except (ValueError,TypeError): return False
@app.route('/api/<kind>',methods=['GET','POST'])
@auth
def collection(kind):
    if kind not in ['customers','agents','couriers','routes']: return jsonify(error='Not found'),404
    if request.method=='GET':
        if kind=='customers': return jsonify(rows('SELECT * FROM customers ORDER BY id DESC'))
        if kind=='agents': return jsonify(rows('SELECT * FROM delivery_agents ORDER BY id DESC'))
        if kind=='routes':
            out=rows('SELECT r.*,a.name agent_name FROM delivery_routes r LEFT JOIN delivery_agents a ON a.id=r.agent_id ORDER BY r.id DESC')
            for r in out:
                r['stops']=rows('SELECT * FROM route_stops WHERE route_id=? ORDER BY position',(r['id'],))
                r['couriers']=rows('SELECT id,tracking_id,destination,status FROM couriers WHERE route_id=? ORDER BY id',(r['id'],))
            return jsonify(out)
        return jsonify(rows('SELECT c.*,s.name sender_name,a.name agent_name FROM couriers c JOIN customers s ON s.id=c.sender_id LEFT JOIN delivery_agents a ON a.id=c.agent_id ORDER BY c.id DESC'))
    if kind=='routes': return save_route()
    return save_record(kind)
@app.route('/api/<kind>/<int:id>', methods=['PUT','DELETE'])
@auth
def record(kind,id):
    if kind not in ['customers','agents','couriers','routes']: return jsonify(error='Not found'),404
    table={'customers':'customers','agents':'delivery_agents','couriers':'couriers','routes':'delivery_routes'}[kind]
    if not one('SELECT id FROM '+table+' WHERE id=?',(id,)): return jsonify(error='Record not found.'),404
    if request.method=='DELETE':
        if session['role']!='admin': return jsonify(error='Only admins can delete records.'),403
        db().execute('DELETE FROM '+table+' WHERE id=?',(id,)); db().commit(); return jsonify(ok=True)
    if kind=='routes': return jsonify(error='Route editing is not supported; create a new route.'),405
    return save_record(kind,id)
def save_record(kind,id=None):
    x=request.get_json(silent=True) or {}
    try:
        if kind=='customers':
            fields=['name','email','phone','address']; required(x,fields)
            if not re.match(r'^[^\s@]+@[^\s@]+\.[^\s@]+$',str(x['email'])): raise ValueError('Enter a valid email address.')
            table='customers'
        elif kind=='agents':
            fields=['name','phone','vehicle','status']; required(x,fields); table='delivery_agents'
            if x['status'] not in ['Active','Off duty']: raise ValueError('Invalid agent status.')
        else:
            fields=['sender_id','receiver_name','receiver_phone','destination','pickup','weight','category','charge','booking_date','expected_date','status','agent_id']; required(x,fields[:-1]); table='couriers'
            if not math.isfinite(float(x['weight'])) or not math.isfinite(float(x['charge'])) or float(x['weight'])<=0 or float(x['charge'])<0: raise ValueError('Weight must be positive and charge cannot be negative.')
            if not valid_date(x['booking_date']) or not valid_date(x['expected_date']) or x['expected_date']<x['booking_date']: raise ValueError('Please enter valid dates; expected date cannot precede booking.')
            if x['status'] not in STATUSES: raise ValueError('Invalid shipment status.')
        values=[x.get(f) if x.get(f)!='' else None for f in fields]
        if id:
            old=one('SELECT * FROM '+table+' WHERE id=?',(id,))
            db().execute('UPDATE '+table+' SET '+','.join(f+'=?' for f in fields)+' WHERE id=?',values+[id])
            if kind=='couriers' and old['status']!=x['status']: db().execute('INSERT INTO shipment_status_history(courier_id,status,note) VALUES(?,?,?)',(id,x['status'],'Status updated'))
        else:
            if kind=='couriers': fields=['tracking_id']+fields; values=['FL-'+uuid.uuid4().hex[:8].upper()]+values
            cur=db().execute('INSERT INTO '+table+'('+','.join(fields)+') VALUES('+','.join('?' for f in fields)+')',values); id=cur.lastrowid
            if kind=='couriers': db().execute('INSERT INTO shipment_status_history(courier_id,status,note) VALUES(?,?,?)',(id,x['status'],'Shipment booked'))
        db().commit(); return jsonify(id=id,ok=True)
    except (ValueError,TypeError) as e: return jsonify(error=str(e)),400
_lookups={}
@app.get('/api/public/track/<tracking>')
def public_track(tracking):
    # No login needed. Rate limited per client IP, and returns no names, phones or addresses.
    ip=request.remote_addr or '?'; now=time.time()
    if len(_lookups)>10000: _lookups.clear()
    hits=[t for t in _lookups.get(ip,[]) if now-t<60]
    if len(hits)>=20: return jsonify(error='Too many lookups. Please wait a minute and try again.'),429
    _lookups[ip]=hits+[now]
    c=one('SELECT id,tracking_id,status,booking_date,expected_date FROM couriers WHERE upper(tracking_id)=upper(?)',(tracking.strip(),))
    if not c: return jsonify(error='Tracking ID not found. Check it and try again.'),404
    c['history']=rows('SELECT status,created_at FROM shipment_status_history WHERE courier_id=? ORDER BY id DESC',(c.pop('id'),)); return jsonify(c)
@app.get('/api/tracking/<tracking>')
@auth
def tracking(tracking):
    c=one('SELECT c.*,s.name sender_name,a.name agent_name FROM couriers c JOIN customers s ON s.id=c.sender_id LEFT JOIN delivery_agents a ON a.id=c.agent_id WHERE upper(c.tracking_id)=upper(?)',(tracking.strip(),))
    if not c:return jsonify(error='Tracking ID not found.'),404
    c['history']=rows('SELECT * FROM shipment_status_history WHERE courier_id=? ORDER BY id DESC',(c['id'],)); return jsonify(c)
OSRM_BASE='https://router.project-osrm.org'
def osrm(stops,optimize=False):
    """Return (route, order). With optimize, OSRM reorders the middle stops (first and last stay fixed) and
    order lists the input indices in visiting order; otherwise order is None."""
    coords=';'.join(f"{float(s['lng'])},{float(s['lat'])}" for s in stops)
    if optimize and len(stops)>2:
        res=requests.get(OSRM_BASE+'/trip/v1/driving/'+coords,params={'overview':'full','geometries':'geojson','roundtrip':'false','source':'first','destination':'last'},timeout=15)
        res.raise_for_status(); data=res.json()
        if data.get('code')!='Ok' or not data.get('trips'): return None,None
        return data['trips'][0],sorted(range(len(stops)),key=lambda i:data['waypoints'][i]['waypoint_index'])
    res=requests.get(OSRM_BASE+'/route/v1/driving/'+coords,params={'overview':'full','geometries':'geojson'},timeout=15)
    res.raise_for_status(); data=res.json()
    if data.get('code')!='Ok' or not data.get('routes'): return None,None
    return data['routes'][0],None
@app.post('/api/route/calculate')
@auth
def calculate():
    x=request.get_json(silent=True) or {}; stops=x.get('stops',[])
    try:
        if not isinstance(stops,list) or not 2<=len(stops)<=25: raise ValueError('Add between 2 and 25 stops.')
        coords=[]
        for s in stops:
            lat=float(s['lat']); lng=float(s['lng'])
            if not math.isfinite(lat) or not math.isfinite(lng) or not -90<=lat<=90 or not -180<=lng<=180: raise ValueError('Invalid coordinates.')
            coords.append(f'{lng},{lat}')
        r,order=osrm(stops,bool(x.get('optimize')))
        if not r: return jsonify(error='No driving route found for these stops.'),400
        return jsonify(distance_km=round(r['distance']/1000,2),duration_min=round(r['duration']/60,1),geometry=r['geometry'],order=order)
    except (ValueError,TypeError,KeyError) as e: return jsonify(error=str(e)),400
    except requests.RequestException: return jsonify(error='Routing service unavailable. Check your internet connection and try again.'),503
def save_route():
    import json
    x=request.get_json(silent=True) or {}; stops=x.get('stops',[])
    try:
        required(x,['name']);
        if not isinstance(stops,list) or not 2<=len(stops)<=25: raise ValueError('A route needs 2 to 25 stops.')
        for s in stops:
            required(s,['label','lat','lng']); lat=float(s['lat']); lng=float(s['lng'])
            if not math.isfinite(lat) or not math.isfinite(lng) or not -90<=lat<=90 or not -180<=lng<=180: raise ValueError('Invalid coordinates.')
        # Metrics must come from OSRM rather than client-supplied values.
        coords=';'.join(f"{float(s['lng'])},{float(s['lat'])}" for s in stops)
        res=requests.get('https://router.project-osrm.org/route/v1/driving/'+coords,params={'overview':'full','geometries':'geojson'},timeout=15); res.raise_for_status(); data=res.json()
        if data.get('code')!='Ok' or not data.get('routes'): return jsonify(error='No driving route found for these stops.'),400
        r=data['routes'][0]; d=db(); cur=d.execute('INSERT INTO delivery_routes(name,agent_id,distance_km,duration_min,geometry) VALUES(?,?,?,?,?)',(x['name'],x.get('agent_id') or None,round(r['distance']/1000,2),round(r['duration']/60,1),json.dumps(r['geometry'])))
        for i,s in enumerate(stops): d.execute('INSERT INTO route_stops(route_id,position,label,lat,lng) VALUES(?,?,?,?,?)',(cur.lastrowid,i,str(s['label']),float(s['lat']),float(s['lng'])))
        ids=x.get('courier_ids') or []
        if not isinstance(ids,list) or len(ids)>200 or not all(type(i) is int for i in ids): raise ValueError('Invalid shipment selection.')
        ids=list(set(ids))
        if ids:
            q=','.join('?'*len(ids))
            if d.execute(f'SELECT count(*) FROM couriers WHERE id IN ({q})',ids).fetchone()[0]!=len(ids): raise ValueError('One or more selected shipments do not exist.')
            d.execute(f'UPDATE couriers SET route_id=? WHERE id IN ({q})',[cur.lastrowid]+ids)
        d.commit(); return jsonify(id=cur.lastrowid,ok=True)
    except (ValueError,TypeError,KeyError) as e: return jsonify(error=str(e)),400
    except requests.RequestException: return jsonify(error='Routing service unavailable. Route was not saved.'),503
@app.get('/api/dashboard')
@auth
def dashboard():
    d=db(); stats={}
    stats['total']=d.execute('SELECT count(*) FROM couriers').fetchone()[0]
    stats['pending']=d.execute("SELECT count(*) FROM couriers WHERE status IN ('Booked','Picked up','Delayed')").fetchone()[0]
    stats['delivered']=d.execute("SELECT count(*) FROM couriers WHERE status='Delivered'").fetchone()[0]
    stats['transit']=d.execute("SELECT count(*) FROM couriers WHERE status IN ('In transit','Out for delivery')").fetchone()[0]
    stats['customers']=d.execute('SELECT count(*) FROM customers').fetchone()[0]; stats['agents']=d.execute("SELECT count(*) FROM delivery_agents WHERE status='Active'").fetchone()[0]
    statuses=rows('SELECT status, count(*) value FROM couriers GROUP BY status'); dates=rows('SELECT booking_date date,count(*) shipments FROM couriers GROUP BY booking_date ORDER BY booking_date DESC LIMIT 7'); dates.reverse()
    return jsonify(stats=stats,statuses=statuses,dates=dates)
@app.get('/api/export/couriers.csv')
@auth
def export():
    data=rows('SELECT c.tracking_id,s.name sender,c.receiver_name,c.pickup,c.destination,c.weight,c.category,c.charge,c.booking_date,c.expected_date,c.status,a.name agent FROM couriers c JOIN customers s ON s.id=c.sender_id LEFT JOIN delivery_agents a ON a.id=c.agent_id ORDER BY c.id DESC')
    out=io.StringIO(); fields=['tracking_id','sender','receiver_name','pickup','destination','weight','category','charge','booking_date','expected_date','status','agent']; w=csv.DictWriter(out,fieldnames=fields); w.writeheader()
    for row in data:
        w.writerow({k: ("'"+v if isinstance(v,str) and v.lstrip().startswith(('=','+','-','@')) else v) for k,v in row.items()})
    return Response(out.getvalue(),mimetype='text/csv',headers={'Content-Disposition':'attachment; filename=shipments.csv'})

# ---- Capstone Planner: exposes the pure-Python algorithms in capstone/ to the web page ----
CAP_LIMITS=dict(parcels=2000,nodes=500,edges=5000,capacity=1000)
def cap_parse(d):
    """Validate an uploaded dataset {depot, capacity, graph:{nodes,edges}, parcels} and build model objects."""
    try:
        g=Graph.from_dict(d['graph']); depot=int(d.get('depot',0)); cap=int(d.get('capacity',50))
        parcels=[Parcel(str(p['id']),int(p['weight']),int(p['priority']),int(p['deadline']),int(p['destination'])) for p in d['parcels']]
    except (KeyError,TypeError,ValueError,AttributeError): raise ValueError('Invalid dataset format. Compare it with the sample dataset.')
    if not 1<=len(parcels)<=CAP_LIMITS['parcels']: raise ValueError(f"Use 1 to {CAP_LIMITS['parcels']} parcels.")
    if not 2<=len(g.nodes)<=CAP_LIMITS['nodes'] or len(g.edges)>CAP_LIMITS['edges']: raise ValueError(f"Use 2 to {CAP_LIMITS['nodes']} nodes and at most {CAP_LIMITS['edges']} roads.")
    if not 1<=cap<=CAP_LIMITS['capacity']: raise ValueError(f"Capacity must be 1 to {CAP_LIMITS['capacity']} kg.")
    if depot not in g.adj: raise ValueError('Depot is not a node in the graph.')
    for p in parcels:
        if p.weight<1 or not 1<=p.priority<=5 or p.deadline<1: raise ValueError(f'Parcel {p.id}: weight>=1, priority 1-5, deadline>=1 required.')
        if p.destination not in g.adj: raise ValueError(f'Parcel {p.id} goes to node {p.destination}, which is not in the graph.')
    return parcels,g,depot,cap
def cap_int(x,key,lo,hi):
    try: v=int(x.get(key))
    except (TypeError,ValueError): raise ValueError(f'{key} must be a whole number.')
    if not lo<=v<=hi: raise ValueError(f'{key} must be between {lo} and {hi}.')
    return v
@app.get('/api/capstone/sample')
@auth
def capstone_sample():
    parcels,g,depot,cap=cap_sample(); return jsonify(depot=depot,capacity=cap,graph=g.to_dict(),parcels=[p.to_dict() for p in parcels])
@app.post('/api/capstone/plan')
@auth
def capstone_plan():
    x=request.get_json(silent=True) or {}
    try:
        mode=x.get('mode','sample')
        if mode=='sample': parcels,g,depot,cap=cap_sample()
        elif mode=='generate':
            n=cap_int(x,'parcels',1,CAP_LIMITS['parcels']); nodes=cap_int(x,'nodes',2,CAP_LIMITS['nodes']); cap=cap_int(x,'capacity',1,CAP_LIMITS['capacity'])
            parcels,g=cap_generate(n,nodes,cap_int(x,'seed',0,10**6)); depot=0
        elif mode=='custom': parcels,g,depot,cap=cap_parse(x.get('dataset') or {})
        else: raise ValueError('Unknown mode.')
        if mode!='custom' and x.get('capacity') not in (None,'') and mode=='sample': cap=cap_int(x,'capacity',1,CAP_LIMITS['capacity'])
        result=cap_plan(parcels,g,depot,cap,bool(x.get('improve'))); result['graph']=g.to_dict(); result['parcel_count']=len(parcels)
        return jsonify(result)
    except ValueError as e: return jsonify(error=str(e)),400
_cap_bench={'at':0,'data':None}
@app.post('/api/capstone/benchmark')
@auth
def capstone_benchmark():
    # Runs about 2 seconds of timing work; reuse a result younger than 30 s so the button cannot hammer the server.
    if time.time()-_cap_bench['at']>30 or not _cap_bench['data']:
        _cap_bench['data']=cap_benchmark.run_all(cap_benchmark.QUICK); _cap_bench['at']=time.time()
    return jsonify(_cap_bench['data'])
init()
if __name__=='__main__': app.run(host=os.environ.get('FLASK_HOST','127.0.0.1'),port=5000,debug=False)
