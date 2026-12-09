import os, sqlite3, secrets
from datetime import datetime, date
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from werkzeug.security import generate_password_hash, check_password_hash

ROOT=os.path.dirname(os.path.abspath(__file__)); DB=os.path.join(ROOT,'thulir.db')
app=Flask(__name__); app.secret_key=os.environ.get('THULIR_SECRET_KEY','change-this-before-deployment')

def connect():
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; c.execute('PRAGMA foreign_keys=ON'); return c

def init_db():
    c=connect(); c.executescript('''
    CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT NOT NULL, phone TEXT UNIQUE NOT NULL, password TEXT NOT NULL, role TEXT NOT NULL DEFAULT 'farmer', language TEXT DEFAULT 'en', created_at TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS centers(id INTEGER PRIMARY KEY, name TEXT NOT NULL, district TEXT NOT NULL, address TEXT NOT NULL, latitude REAL, longitude REAL, total_capacity REAL NOT NULL DEFAULT 1000, used_capacity REAL NOT NULL DEFAULT 0, farmers_queue INTEGER NOT NULL DEFAULT 0, wait_minutes INTEGER NOT NULL DEFAULT 0, opening_hours TEXT DEFAULT '08:00 AM - 05:00 PM', contact TEXT DEFAULT '', crops TEXT DEFAULT 'Paddy, Groundnut, Maize', active INTEGER DEFAULT 1);
    CREATE TABLE IF NOT EXISTS bookings(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id), center_id INTEGER NOT NULL REFERENCES centers(id), crop TEXT NOT NULL, quantity REAL NOT NULL, booking_date TEXT NOT NULL, slot TEXT NOT NULL, token TEXT UNIQUE NOT NULL, status TEXT NOT NULL DEFAULT 'Waiting', created_at TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS market_products(id INTEGER PRIMARY KEY, name TEXT NOT NULL, category TEXT NOT NULL, description TEXT NOT NULL, price REAL NOT NULL, unit TEXT NOT NULL DEFAULT 'kg', stock REAL NOT NULL DEFAULT 0, grower TEXT NOT NULL, origin TEXT NOT NULL, emoji TEXT NOT NULL DEFAULT '🥬', active INTEGER NOT NULL DEFAULT 1);
    CREATE TABLE IF NOT EXISTS market_orders(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id), order_code TEXT UNIQUE NOT NULL, total REAL NOT NULL, status TEXT NOT NULL DEFAULT 'Received', delivery_method TEXT NOT NULL, delivery_note TEXT DEFAULT '', created_at TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS market_order_items(id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL REFERENCES market_orders(id), product_id INTEGER NOT NULL REFERENCES market_products(id), quantity REAL NOT NULL, unit_price REAL NOT NULL);
    ''')
    if c.execute('SELECT COUNT(*) FROM market_products').fetchone()[0]==0:
        c.executemany('INSERT INTO market_products(name,category,description,price,unit,stock,grower,origin,emoji) VALUES(?,?,?,?,?,?,?,?,?)',[
        ('Country Tomato','Vegetables','Naturally ripened, locally harvested tomatoes.',32,'kg',85,'Lakshmi Farms','Thiruvallur','🍅'),
        ('Fresh Spinach','Leafy Greens','Tender greens harvested in small batches.',24,'bunch',42,'Green Patch Collective','Avadi','🥬'),
        ('Small Onion','Vegetables','Aromatic small onions from a family grower.',58,'kg',60,'Selvam Family Farm','Poonamallee','🧅'),
        ('Carrot','Root Vegetables','Crunchy seasonal carrots, sorted after harvest.',46,'kg',75,'Hillview Growers','Ooty','🥕'),
        ('Farm Brinjal','Vegetables','Fresh purple brinjal picked for this week.',38,'kg',50,'Lakshmi Farms','Thiruvallur','🍆'),
        ('Coriander Leaves','Herbs','Fresh fragrant coriander bunches.',15,'bunch',90,'Green Patch Collective','Avadi','🌿'),
        ('Country Cucumber','Vegetables','Locally grown crisp cucumber.',28,'kg',48,'Selvam Family Farm','Poonamallee','🥒'),
        ('Red Radish','Root Vegetables','Peppery radishes harvested young and crisp.',30,'bunch',35,'Hillview Growers','Ooty','🔴')])
    if c.execute('SELECT COUNT(*) FROM centers').fetchone()[0]==0:
        c.executemany('''INSERT INTO centers(name,district,address,latitude,longitude,total_capacity,used_capacity,farmers_queue,wait_minutes,contact,crops) VALUES(?,?,?,?,?,?,?,?,?,?,?)''',[
        ('Avadi Procurement Centre','Tiruvallur','Avadi, Tamil Nadu, India',13.1143,80.1098,1200,760,23,48,'+91 98765 43210','Paddy, Groundnut, Maize'),
        ('Poonamallee Procurement Centre','Tiruvallur','Poonamallee, Tamil Nadu, India',13.0480,80.0950,900,510,14,30,'+91 98765 43211','Paddy, Groundnut'),
        ('Thiruvallur Central Procurement Centre','Tiruvallur','Thiruvallur, Tamil Nadu, India',13.1430,79.9080,1500,980,31,65,'+91 98765 43212','Paddy, Wheat, Maize'),
        ('Ambattur Procurement Centre','Chennai, Tamil Nadu','Ambattur, Chennai, Tamil Nadu, India',13.1143,80.1548,800,320,9,20,'+91 98765 43213','Paddy, Maize')])
    if c.execute("SELECT COUNT(*) FROM users WHERE role='officer'").fetchone()[0]==0:
        c.execute('INSERT INTO users(name,phone,password,role,created_at) VALUES(?,?,?,?,?)',('Demo Officer','9000000001',generate_password_hash('officer123'),'officer',datetime.now().isoformat()))
    c.commit(); c.close()

def login_required(f):
    @wraps(f)
    def w(*a,**kw):
        if not session.get('uid'): return redirect(url_for('login'))
        return f(*a,**kw)
    return w

def officer_required(f):
    @wraps(f)
    def w(*a,**kw):
        if not session.get('uid'): return redirect(url_for('login'))
        if session.get('role')!='officer': flash('Officer access required.','error'); return redirect(url_for('dashboard'))
        return f(*a,**kw)
    return w

@app.context_processor
def common(): return {'today':date.today().isoformat()}

@app.route('/')
def home():
    # First screen: let farmers choose their preferred selling channel.
    return render_template('choice.html')

@app.route('/thulir')
def thulir_home():
    # Existing Thulir procurement-centre experience remains a separate destination.
    c=connect(); centers=c.execute('SELECT * FROM centers WHERE active=1 ORDER BY name').fetchall(); totals=c.execute("SELECT COUNT(*) n, COALESCE(SUM(total_capacity),0) total, COALESCE(SUM(used_capacity),0) used, COALESCE(SUM(farmers_queue),0) queue FROM centers WHERE active=1").fetchone(); c.close()
    return render_template('home.html',centers=centers,totals=totals)

@app.route('/root-radish')
def root_radish():
    return redirect(url_for('market'))

@app.route('/register',methods=['GET','POST'])
def register():
    if request.method=='POST':
        name=request.form.get('name','').strip(); phone=request.form.get('phone','').strip(); pw=request.form.get('password',''); lang=request.form.get('language','en')
        if not name or not phone or len(pw)<6: flash('Enter all details. Password must be at least 6 characters.','error')
        else:
            c=connect()
            try: c.execute('INSERT INTO users(name,phone,password,language,created_at) VALUES(?,?,?,?,?)',(name,phone,generate_password_hash(pw),lang,datetime.now().isoformat())); c.commit(); flash('Account created. Please sign in.','success'); return redirect(url_for('login'))
            except sqlite3.IntegrityError: flash('This mobile number is already registered.','error')
            finally: c.close()
    return render_template('auth.html',mode='register')

@app.route('/login',methods=['GET','POST'])
def login():
    if request.method=='POST':
        c=connect(); u=c.execute('SELECT * FROM users WHERE phone=?',(request.form.get('phone','').strip(),)).fetchone(); c.close()
        if u and check_password_hash(u['password'],request.form.get('password','')):
            session.clear(); session.update(uid=u['id'],name=u['name'],role=u['role'],language=u['language']); return redirect(url_for('dashboard'))
        flash('Incorrect mobile number or password.','error')
    return render_template('auth.html',mode='login')

@app.route('/logout')
def logout(): session.clear(); return redirect(url_for('home'))

@app.route('/dashboard')
@login_required
def dashboard():
    if session['role']=='officer': return redirect(url_for('officer'))
    c=connect(); bookings=c.execute('SELECT b.*,c.name center_name FROM bookings b JOIN centers c ON c.id=b.center_id WHERE b.user_id=? ORDER BY b.id DESC',(session['uid'],)).fetchall(); centers=c.execute('SELECT * FROM centers WHERE active=1 ORDER BY name').fetchall(); c.close()
    return render_template('farmer.html',bookings=bookings,centers=centers)

@app.route('/book',methods=['POST'])
@login_required
def book():
    if session['role']!='farmer': return redirect(url_for('officer'))
    try: center_id=int(request.form['center_id']); qty=float(request.form['quantity']); d=date.fromisoformat(request.form['booking_date'])
    except Exception: flash('Please enter valid booking details.','error'); return redirect(url_for('dashboard'))
    crop=request.form.get('crop','').strip(); slot=request.form.get('slot','')
    if qty<=0 or d<date.today() or not crop or not slot: flash('Check crop, quantity, date and time slot.','error'); return redirect(url_for('dashboard'))
    c=connect(); center=c.execute('SELECT * FROM centers WHERE id=? AND active=1',(center_id,)).fetchone()
    if not center or center['total_capacity']-center['used_capacity']<qty: c.close(); flash('Selected centre does not have enough available capacity for this quantity.','error'); return redirect(url_for('dashboard'))
    token='TH-'+datetime.now().strftime('%y%m%d')+'-'+secrets.token_hex(2).upper()
    c.execute('INSERT INTO bookings(user_id,center_id,crop,quantity,booking_date,slot,token,created_at) VALUES(?,?,?,?,?,?,?,?)',(session['uid'],center_id,crop,qty,d.isoformat(),slot,token,datetime.now().isoformat()))
    c.execute('UPDATE centers SET farmers_queue=farmers_queue+1 WHERE id=?',(center_id,)); c.commit(); c.close(); flash('Booking created. Your token is '+token,'success'); return redirect(url_for('dashboard'))

@app.route('/api/centers')
def api_centers():
    c=connect(); rows=c.execute('SELECT * FROM centers WHERE active=1').fetchall(); c.close()
    return jsonify([dict(x,available_capacity=max(0,x['total_capacity']-x['used_capacity']),used_percent=round(100*x['used_capacity']/x['total_capacity'],1) if x['total_capacity'] else 0) for x in rows])

@app.route('/api/queue/<int:bid>')
@login_required
def api_queue(bid):
    c=connect(); b=c.execute('SELECT * FROM bookings WHERE id=? AND user_id=?',(bid,session['uid'])).fetchone()
    if not b: c.close(); return jsonify({'error':'not found'}),404
    ahead=c.execute("SELECT COUNT(*) FROM bookings WHERE center_id=? AND booking_date=? AND slot=? AND id<? AND status IN ('Waiting','Approved')",(b['center_id'],b['booking_date'],b['slot'],bid)).fetchone()[0]; c.close()
    return jsonify({'position':ahead+1,'wait_minutes':ahead*12,'status':b['status']})

@app.route('/officer')
@officer_required
def officer():
    c=connect(); centers=c.execute('SELECT * FROM centers ORDER BY name').fetchall(); bookings=c.execute('SELECT b.*,u.name farmer,c.name center_name FROM bookings b JOIN users u ON u.id=b.user_id JOIN centers c ON c.id=b.center_id ORDER BY b.booking_date,b.slot,b.id DESC').fetchall(); c.close(); return render_template('officer.html',centers=centers,bookings=bookings)

@app.route('/officer/center',methods=['POST'])
@officer_required
def update_center():
    try:
        cid=int(request.form['center_id']); total=float(request.form['total_capacity']); used=float(request.form['used_capacity']); queue=int(request.form['farmers_queue']); wait=int(request.form['wait_minutes'])
        if total<=0 or used<0 or used>total or queue<0 or wait<0: raise ValueError()
        c=connect(); c.execute('UPDATE centers SET total_capacity=?,used_capacity=?,farmers_queue=?,wait_minutes=?,opening_hours=?,contact=? WHERE id=?',(total,used,queue,wait,request.form.get('opening_hours',''),request.form.get('contact',''),cid)); c.commit(); c.close(); flash('Centre inventory updated.','success')
    except Exception: flash('Invalid centre values. Used capacity must not exceed total capacity.','error')
    return redirect(url_for('officer'))

@app.route('/officer/status/<int:bid>',methods=['POST'])
@officer_required
def update_booking(bid):
    status=request.form.get('status')
    if status not in ['Waiting','Approved','Completed','Cancelled']: flash('Invalid status.','error')
    else:
        c=connect(); old=c.execute('SELECT center_id,status FROM bookings WHERE id=?',(bid,)).fetchone(); c.execute('UPDATE bookings SET status=? WHERE id=?',(status,bid))
        if old and old['status'] in ['Waiting','Approved'] and status in ['Completed','Cancelled']: c.execute('UPDATE centers SET farmers_queue=MAX(0,farmers_queue-1) WHERE id=?',(old['center_id'],))
        c.commit(); c.close(); flash('Booking status updated.','success')
    return redirect(url_for('officer'))

@app.route('/market')
def market():
    q=request.args.get('q','').strip(); category=request.args.get('category','All')
    c=connect(); sql='SELECT * FROM market_products WHERE active=1 AND stock>0'; args=[]
    if category!='All': sql+=' AND category=?'; args.append(category)
    if q: sql+=' AND (name LIKE ? OR grower LIKE ? OR origin LIKE ?)'; args.extend([f'%{q}%']*3)
    products=c.execute(sql+' ORDER BY category,name',args).fetchall()
    categories=[r['category'] for r in c.execute('SELECT DISTINCT category FROM market_products WHERE active=1 ORDER BY category').fetchall()]
    growers=c.execute('SELECT grower,origin,COUNT(*) products FROM market_products WHERE active=1 GROUP BY grower,origin ORDER BY grower').fetchall()
    c.close(); cart=session.get('market_cart',{}); cart_count=sum(int(v) for v in cart.values())
    return render_template('market.html',products=products,categories=categories,growers=growers,q=q,category=category,cart_count=cart_count)

@app.route('/market/cart/add/<int:pid>',methods=['POST'])
def market_add(pid):
    c=connect(); product=c.execute('SELECT id,stock FROM market_products WHERE id=? AND active=1',(pid,)).fetchone(); c.close()
    if not product: flash('That harvest is no longer available.','error')
    else:
        try: qty=max(1,min(20,int(request.form.get('quantity',1))))
        except ValueError: qty=1
        cart=session.get('market_cart',{}); cart[str(pid)]=min(int(cart.get(str(pid),0))+qty,int(product['stock'])); session['market_cart']=cart
        flash('Added to your harvest basket.','success')
    return redirect(request.referrer or url_for('market'))

@app.route('/market/cart',methods=['GET','POST'])
def market_cart():
    cart=session.get('market_cart',{})
    if request.method=='POST':
        updated={}
        for key,value in request.form.items():
            if key.startswith('qty_'):
                pid=key[4:]
                try: qty=int(value)
                except ValueError: qty=0
                if qty>0: updated[pid]=min(qty,50)
        session['market_cart']=updated; cart=updated; flash('Basket updated.','success')
    c=connect(); items=[]; total=0
    for pid,qty in cart.items():
        row=c.execute('SELECT * FROM market_products WHERE id=? AND active=1',(pid,)).fetchone()
        if row:
            line=row['price']*int(qty); total+=line; items.append({'product':row,'qty':int(qty),'line':line})
    c.close(); return render_template('market_cart.html',items=items,total=total)

@app.route('/market/checkout',methods=['POST'])
@login_required
def market_checkout():
    cart=session.get('market_cart',{})
    if not cart: flash('Your basket is empty.','error'); return redirect(url_for('market'))
    method=request.form.get('delivery_method','Pickup')
    if method not in ('Pickup','Local delivery'): method='Pickup'
    c=connect(); items=[]; total=0
    for pid,qty in cart.items():
        row=c.execute('SELECT * FROM market_products WHERE id=? AND active=1',(pid,)).fetchone()
        if not row or int(qty)<=0 or row['stock']<int(qty): c.close(); flash('A harvest item changed or has insufficient stock. Please review your basket.','error'); return redirect(url_for('market_cart'))
        items.append((row,int(qty))); total+=row['price']*int(qty)
    code='RR-'+datetime.now().strftime('%y%m%d')+'-'+secrets.token_hex(2).upper()
    cur=c.execute('INSERT INTO market_orders(user_id,order_code,total,delivery_method,delivery_note,created_at) VALUES(?,?,?,?,?,?)',(session['uid'],code,total,method,request.form.get('delivery_note','').strip(),datetime.now().isoformat()))
    oid=cur.lastrowid
    for row,qty in items:
        c.execute('INSERT INTO market_order_items(order_id,product_id,quantity,unit_price) VALUES(?,?,?,?)',(oid,row['id'],qty,row['price']))
        c.execute('UPDATE market_products SET stock=stock-? WHERE id=?',(qty,row['id']))
    c.commit(); c.close(); session['market_cart']={}; flash('Order placed: '+code+'. Payment is not collected in this demo.','success'); return redirect(url_for('market_orders'))

@app.route('/market/orders')
@login_required
def market_orders():
    c=connect(); orders=c.execute('SELECT * FROM market_orders WHERE user_id=? ORDER BY id DESC',(session['uid'],)).fetchall(); details={}
    for order in orders:
        details[order['id']]=c.execute('SELECT i.*,p.name,p.unit,p.emoji FROM market_order_items i JOIN market_products p ON p.id=i.product_id WHERE i.order_id=?',(order['id'],)).fetchall()
    c.close(); return render_template('market_orders.html',orders=orders,details=details)

@app.route('/about')
def about(): return render_template('about.html')
    
init_db()
if __name__=='__main__':
    init_db(); app.run(host='127.0.0.1',port=5000,debug=True)
