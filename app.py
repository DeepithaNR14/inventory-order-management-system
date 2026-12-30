"""Stockroom — JBAS Team 4 classroom application."""
import csv, io, os, secrets, sqlite3
from pathlib import Path
from flask import Flask, g, request, session, render_template, redirect, flash, abort, Response
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config.update(SECRET_KEY=secrets.token_hex(32), SESSION_COOKIE_SAMESITE='Strict',
                  MAX_CONTENT_LENGTH=512000)
DB=os.getenv('STOCKROOM_DB',str(Path(__file__).with_name('stock.db')))

def connect():
    db=sqlite3.connect(DB)
    db.row_factory=sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    return db

def init():
    db=connect()
    with db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS users(name TEXT PRIMARY KEY,password TEXT);
        CREATE TABLE IF NOT EXISTS products(id INTEGER PRIMARY KEY,sku TEXT UNIQUE,name TEXT,
          category TEXT, supplier TEXT, price INTEGER, minimum INTEGER, qty INTEGER DEFAULT 0 CHECK(qty>=0));
        CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY,customer TEXT,contact TEXT,
          state TEXT DEFAULT 'Pending', created TEXT DEFAULT (datetime('now','+330 minutes')), actor TEXT);
        CREATE TABLE IF NOT EXISTS lines(oid INTEGER REFERENCES orders,pid INTEGER REFERENCES products,
          label TEXT, units INTEGER, price INTEGER, PRIMARY KEY(oid,pid));
        CREATE TABLE IF NOT EXISTS movements(id INTEGER PRIMARY KEY,pid INTEGER REFERENCES products,
          delta INTEGER,balance INTEGER,reason TEXT,actor TEXT,created TEXT DEFAULT (datetime('now','+330 minutes')));
        """)
        if not db.execute('SELECT 1 FROM users').fetchone():
            for role in ['admin','staff']:
                db.execute('INSERT INTO users VALUES(?,?)',(role,generate_password_hash('Team4Demo!')))
            for sku,name,cat,supplier,price,minimum,qty in [
                ('KB-01','Wireless keyboard','Accessories','Orbit Supply',129900,5,14),
                ('MS-02','Optical mouse','Accessories','Orbit Supply',44900,8,6),
                ('CB-03','USB-C cable','Cables','Nova Parts',24950,10,30),
                ('HD-04','USB hub','Adapters','Nova Parts',89900,4,0),
                ('ST-05','Laptop stand','Furniture','Desk Works',149900,3,9)]:
                pid=db.execute('INSERT INTO products VALUES(NULL,?,?,?,?,?,?,?)',
                               (sku,name,cat,supplier,price,minimum,qty)).lastrowid
                if qty:
                    db.execute("INSERT INTO movements(pid,delta,balance,reason,actor) VALUES(?,?,?,'Opening','admin')",(pid,qty,qty))
    db.close()

init()

@app.before_request
def start():
    g.db=connect()
    session.setdefault('token',secrets.token_hex(20))
    if request.method=='POST':
        if request.form.get('token')!=session['token']:
            abort(403,'Refresh the page and try again.')
        if request.path!='/login' and not session.get('user'):
            abort(403)

@app.teardown_request
def close(error):
    if 'db' in g: g.db.close()

@app.template_filter('money')
def money(n):
    return f'₹{n//100:,}.{n%100:02d}'

@app.post('/login')
def login():
    u=g.db.execute('SELECT * FROM users WHERE name=?',(request.form.get('user'),)).fetchone()
    if u and check_password_hash(u['password'],request.form.get('password','')):
        session.clear()
        session['user']=u['name']
    else:
        flash('Incorrect account or password.')
    return redirect('/')

@app.post('/logout')
def logout():
    session.clear()
    return redirect('/')

def rows(sql,args=()):
    return g.db.execute(sql,args).fetchall()

ORDER_SQL="""SELECT o.*,sum(l.units*l.price) total FROM orders o JOIN lines l ON o.id=l.oid
             GROUP BY o.id ORDER BY o.id DESC"""
LOG_SQL="""SELECT m.*,p.sku,p.name FROM movements m JOIN products p ON p.id=m.pid ORDER BY m.id DESC"""

@app.get('/')
def home():
    if not session.get('user'):
        return render_template('login.html')
    products=rows('SELECT * FROM products ORDER BY name')
    orders=rows(ORDER_SQL)
    return render_template('index.html',products=products,orders=orders,logs=rows(LOG_SQL),
        low=[p for p in products if p['qty']<=p['minimum']],
        value=sum(p['qty']*p['price'] for p in products),
        sales=sum(o['total'] for o in orders if o['state']=='Completed'),
        pending=sum(o['state']=='Pending' for o in orders))

def field(key,optional=False):
    s=request.form.get(key,'').strip()
    if len(s)>100 or (not s and not optional):
        raise ValueError('Check '+key)
    return s

def number(key,minimum=1):
    s=field(key)
    if not s.isdecimal() or not minimum<=int(s)<=1000000:
        raise ValueError('Check the quantity or limit.')
    return int(s)

def move(pid,delta,reason):
    row=g.db.execute('SELECT qty FROM products WHERE id=?',(pid,)).fetchone()
    if not row or not 0<=row['qty']+delta<=1000000:
        raise ValueError('Not enough stock or quantity outside 0–1,000,000. No changes saved.')
    balance=row['qty']+delta
    g.db.execute('UPDATE products SET qty=? WHERE id=?',(balance,pid))
    g.db.execute('INSERT INTO movements(pid,delta,balance,reason,actor) VALUES(?,?,?,?,?)',
                 (pid,delta,balance,reason,session['user']))

def product(pid):
    import re
    price=field('price')
    if not re.fullmatch(r'[0-9]{1,6}(\.[0-9]{1,2})?',price):
        raise ValueError('Use a price below ₹1,000,000 with up to two decimals.')
    whole,_,fraction=price.partition('.')
    paise=int(whole)*100+int(fraction.ljust(2,'0'))
    if not paise:
        raise ValueError('Price must be positive.')
    values=(field('sku').upper(),field('name'),field('category'),field('supplier'),paise,number('minimum',0))
    if pid:
        if not g.db.execute('UPDATE products SET sku=?,name=?,category=?,supplier=?,price=?,minimum=? WHERE id=?',values+(pid,)).rowcount:
            raise ValueError('Unknown product.')
    else:
        pid=g.db.execute('INSERT INTO products(sku,name,category,supplier,price,minimum) VALUES(?,?,?,?,?,?)',values).lastrowid
        opening=number('opening',0)
        if opening:
            move(pid,opening,'Opening')

def create_order():
    oid=g.db.execute('INSERT INTO orders(customer,contact,actor) VALUES(?,?,?)',
                     (field('customer'),field('contact',True),session['user'])).lastrowid
    count=0
    for p in rows('SELECT * FROM products'):
        key='qty_'+str(p['id'])
        if not request.form.get(key):
            continue
        n=number(key,0)
        if n:
            move(p['id'],-n,f'Order #{oid}')
            g.db.execute('INSERT INTO lines VALUES(?,?,?,?,?)',
                (oid,p['id'],p['sku']+' · '+p['name'],n,p['price']))
            count+=1
    if not count:
        raise ValueError('Enter at least one item quantity.')
    return f'Order #{oid} created. Stock reserved.'

@app.post('/save/<action>/<int:pid>')
def save(action,pid):
    if action in ('product','adjust') and session['user']!='admin':
        abort(403)
    target='orders' if action in ('order','complete','cancel') else 'inventory'
    message='Changes saved.'
    try:
        with g.db:
            # Serialize writers before checking stock. An exception undoes every line.
            g.db.execute('BEGIN IMMEDIATE')
            if action=='product':
                product(pid)
            elif action in ('receive','adjust'):
                move(pid,number('amount')*(1 if action=='receive' else -1),field('reason'))
            elif action=='order':
                message=create_order()
            elif action in ('complete','cancel'):
                state='Completed' if action=='complete' else 'Cancelled'
                if not g.db.execute("UPDATE orders SET state=? WHERE id=? AND state='Pending'",(state,pid)).rowcount:
                    raise ValueError('Only pending orders can change.')
                if action=='cancel':
                    for line in rows('SELECT * FROM lines WHERE oid=?',(pid,)):
                        move(line['pid'],line['units'],f'Cancelled #{pid}')
            else:
                abort(404)
    except ValueError as e:
        message=str(e)
    except sqlite3.IntegrityError:
        message='Use a unique SKU. No changes saved.'
    flash(message)
    return redirect('/#'+target)

@app.get('/order/<int:oid>')
def receipt(oid):
    if not session.get('user'):
        abort(403)
    order=g.db.execute('SELECT * FROM orders WHERE id=?',(oid,)).fetchone()
    if not order:
        abort(404)
    lines=rows('SELECT * FROM lines WHERE oid=?',(oid,))
    return render_template('receipt.html',o=order,lines=lines,total=sum(x['units']*x['price'] for x in lines))

@app.get('/report/<kind>')
def report(kind):
    if not session.get('user'):
        abort(403)
    sql={'inventory':'SELECT * FROM products','orders':ORDER_SQL,'movements':LOG_SQL}.get(kind)
    if not sql:
        abort(404)
    out=io.StringIO()
    writer=csv.writer(out)
    cur=g.db.execute(sql)
    names=[col[0] for col in cur.description]
    writer.writerow([k+'_INR' if k in ('price','total') else k for k in names])
    for row in cur:
        values=[]
        for k,v in zip(names,row):
            if k in ('price','total'):
                v=money(v)[1:].replace(',','')
            elif isinstance(v,str) and v.lstrip().startswith(('=','+','-','@')):
                v="'"+v
            values.append(v)
        writer.writerow(values)
    return Response('\ufeff'+out.getvalue(),mimetype='text/csv',
        headers={'Content-Disposition':'attachment; filename='+kind+'.csv'})

if __name__=='__main__':
    app.run(host='127.0.0.1',port=8004)

