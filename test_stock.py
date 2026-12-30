import os,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
with tempfile.NamedTemporaryFile(dir='.',suffix='.db',delete=False) as t:
    os.environ['STOCKROOM_DB']=t.name
from app import app,connect,money
app.testing=True
admin,staff=app.test_client(),app.test_client()

def post(client,path,code=302,**data):
    client.get('/')
    with client.session_transaction() as s:
        data['token']=s['token']
    r=client.post(path,data=data)
    assert r.status_code==code,(path,r.status_code)
    return r

def one(sql):
    db=connect()
    try:
        return db.execute(sql).fetchone()[0]
    finally:
        db.close()

try:
    assert money(1250)=='\u20b912.50'
    assert admin.get('/report/orders').status_code==403
    assert admin.post('/login').status_code==403
    for client,role in [(admin,'admin'),(staff,'staff')]:
        post(client,'/login',user=role,password='Team4Demo!')
        page=client.get('/').get_data(as_text=True)
        assert 'Store overview' in page and 'Optical mouse (6)' in page
        assert ('Write off' in page)==(role=='admin')
    post(staff,'/save/product/0',403)
    post(staff,'/save/adjust/1',403)
    p=dict(sku='TEST',name='Notebook',price='10.50',category='Paper',supplier='Alpha',minimum=2,opening=4)
    post(admin,'/save/product/0',**p)
    post(admin,'/save/product/0',**p)
    assert one('select count(*) from products')==6
    post(staff,'/save/receive/6',amount=3,reason='Delivery')
    post(admin,'/save/adjust/6',amount=1,reason='Damage')
    qty='select qty from products where id=6'
    assert one(qty)==6
    post(staff,'/save/order/0',customer='Test',qty_1=1,qty_6=7)
    assert one('select qty from products where id=1')==14
    assert one('select count(*) from orders')==0
    post(staff,'/save/order/0',customer='Test',qty_1=1,qty_6=4)
    assert one(qty)==2 and 'Notebook (2)' in admin.get('/').get_data(as_text=True)
    p['price']='15.20'
    post(admin,'/save/product/6',**p)
    assert '1,341.00' in staff.get('/order/1').get_data(as_text=True)
    for _ in range(2):
        post(staff,'/save/cancel/1')
    assert one(qty)==6
    post(staff,'/save/order/0',customer='Test',qty_6=2)
    post(staff,'/save/complete/2')
    post(staff,'/save/cancel/2')
    assert one(qty)==4 and one('select state from orders where id=2')=='Completed'
    assert one('select sum(delta) from movements where pid=6')==4
    for kind in ['orders','inventory','movements']:
        r=staff.get('/report/'+kind)
        assert r.status_code==200 and b'csv' in r.content_type.encode()
    assert b'30.40' in admin.get('/report/orders').data
    post(staff,'/logout')
    assert staff.get('/order/1').status_code==403
    print('All stock, permissions, order, page and report checks passed.')
finally:
    os.unlink(t.name)
