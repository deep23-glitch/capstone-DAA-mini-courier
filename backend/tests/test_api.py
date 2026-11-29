import os, sys, tempfile, unittest
from unittest.mock import patch, Mock
sys.path.insert(0,os.path.dirname(os.path.dirname(__file__)))
tmp=tempfile.TemporaryDirectory()
os.environ['COURIER_DATABASE']=os.path.join(tmp.name,'test.db')
from app import app

class ApiTests(unittest.TestCase):
    def setUp(self): self.client=app.test_client()
    def login(self,user='admin',password='admin123'):
        return self.client.post('/api/login',json={'username':user,'password':password})
    def test_auth_and_access(self):
        self.assertEqual(self.client.get('/api/couriers').status_code,401)
        self.assertEqual(self.login('admin','wrong').status_code,401)
        self.assertEqual(self.login('staff','staff123').status_code,200)
        self.assertEqual(self.client.delete('/api/couriers/1').status_code,403)
        self.client.post('/api/logout'); self.assertEqual(self.client.get('/api/me').status_code,401)
    def test_shipment_lifecycle(self):
        self.login()
        c=self.client.post('/api/customers',json={'name':'Test person','email':'test@example.org','phone':'123','address':'Here'}).json['id']
        shipment={'sender_id':c,'receiver_name':'Receiver','receiver_phone':'123','pickup':'Here','destination':'There','weight':1.2,'category':'General','charge':3,'booking_date':'2026-01-01','expected_date':'2026-01-02','status':'Booked','agent_id':''}
        result=self.client.post('/api/couriers',json=shipment); self.assertEqual(result.status_code,200)
        id=result.json['id']; couriers=self.client.get('/api/couriers').json; courier=next(x for x in couriers if x['id']==id)
        shipment['status']='Delivered'; self.assertEqual(self.client.put(f'/api/couriers/{id}',json=shipment).status_code,200)
        tracked=self.client.get('/api/tracking/'+courier['tracking_id']).json
        self.assertEqual(tracked['status'],'Delivered'); self.assertEqual(len(tracked['history']),2)
        self.assertIn(courier['tracking_id'],self.client.get('/api/export/couriers.csv').get_data(as_text=True))
        self.assertEqual(self.client.delete(f'/api/customers/{c}').status_code,400)
        self.assertEqual(self.client.delete(f'/api/couriers/{id}').status_code,200)
        self.assertEqual(self.client.delete(f'/api/customers/{c}').status_code,200)
    def test_validation(self):
        self.login(); self.assertEqual(self.client.post('/api/customers',json={'name':'x','email':'bad','phone':'1','address':'a'}).status_code,400)
        self.assertEqual(self.client.post('/api/route/calculate',json={'stops':[{'lat':999,'lng':1},{'lat':1,'lng':2}]}).status_code,400)
        self.assertEqual(self.client.get('/api/tracking/nonexistent').status_code,404)
    @patch('app.requests.get')
    def test_routes(self,get):
        self.login(); get.return_value=Mock(json=lambda:{'code':'Ok','routes':[{'distance':4000,'duration':600,'geometry':{'type':'LineString','coordinates':[[0,0],[1,1]]}}]},raise_for_status=lambda:None)
        stops=[{'lat':0,'lng':0,'label':'Start'},{'lat':1,'lng':1,'label':'Finish'}]
        r=self.client.post('/api/route/calculate',json={'stops':stops}); self.assertEqual(r.json['distance_km'],4)
        r=self.client.post('/api/routes',json={'name':'Test route','stops':stops}); self.assertEqual(r.status_code,200)
        id=r.json['id']; route=next(x for x in self.client.get('/api/routes').json if x['id']==id); self.assertEqual(len(route['stops']),2)
        self.assertEqual(self.client.delete('/api/routes/'+str(id)).status_code,200)
    def test_public_tracking(self):
        anon=app.test_client(); self.login()
        tid=next(iter(self.client.get('/api/couriers').json))['tracking_id']
        r=anon.get('/api/public/track/'+tid.lower()); self.assertEqual(r.status_code,200)
        body=r.get_data(as_text=True)
        self.assertEqual(r.json['tracking_id'],tid); self.assertTrue(r.json['history'])
        for leaked in ('receiver','phone','sender','address','destination','pickup','+1 415'): self.assertNotIn(leaked,body)
        self.assertEqual(anon.get('/api/public/track/NOPE').status_code,404)
        self.assertEqual(anon.get('/api/couriers').status_code,401)
    def test_public_tracking_rate_limit(self):
        import app as m; m._lookups.clear(); anon=app.test_client()
        codes=[anon.get('/api/public/track/NOPE').status_code for _ in range(21)]
        self.assertEqual(codes[:20],[404]*20); self.assertEqual(codes[20],429); m._lookups.clear()
    @patch('app.requests.get')
    def test_optimized_route_and_linking(self,get):
        self.login()
        trip={'code':'Ok','trips':[{'distance':9000,'duration':900,'geometry':{'type':'LineString','coordinates':[[0,0],[1,1]]}}],
              'waypoints':[{'waypoint_index':0},{'waypoint_index':2},{'waypoint_index':1},{'waypoint_index':3}]}
        get.return_value=Mock(json=lambda:trip,raise_for_status=lambda:None)
        stops=[{'lat':0,'lng':0,'label':'A'},{'lat':1,'lng':1,'label':'B'},{'lat':2,'lng':2,'label':'C'},{'lat':3,'lng':3,'label':'D'}]
        r=self.client.post('/api/route/calculate',json={'stops':stops,'optimize':True}); self.assertEqual(r.json['order'],[0,2,1,3])
        self.assertIn('/trip/v1/',get.call_args[0][0])
        get.return_value=Mock(json=lambda:{'code':'Ok','routes':[trip['trips'][0]]},raise_for_status=lambda:None)
        r=self.client.post('/api/route/calculate',json={'stops':stops}); self.assertIsNone(r.json['order']); self.assertIn('/route/v1/',get.call_args[0][0])
        cid=self.client.get('/api/couriers').json[0]['id']
        self.assertEqual(self.client.post('/api/routes',json={'name':'Bad','stops':stops[:2],'courier_ids':[999999]}).status_code,400)
        self.assertEqual(self.client.post('/api/routes',json={'name':'Bad','stops':stops[:2],'courier_ids':['x']}).status_code,400)
        self.assertEqual([x for x in self.client.get('/api/routes').json if x['name']=='Bad'],[])
        rid=self.client.post('/api/routes',json={'name':'Linked','stops':stops[:2],'courier_ids':[cid]}).json['id']
        route=next(x for x in self.client.get('/api/routes').json if x['id']==rid); self.assertEqual([c['id'] for c in route['couriers']],[cid])
        self.assertEqual(next(c for c in self.client.get('/api/couriers').json if c['id']==cid)['route_id'],rid)
        self.assertEqual(self.client.delete(f'/api/routes/{rid}').status_code,200)
        self.assertIsNone(next(c for c in self.client.get('/api/couriers').json if c['id']==cid)['route_id'])
    def test_capstone_endpoints(self):
        anon=app.test_client(); self.assertEqual(anon.post('/api/capstone/plan',json={}).status_code,401)
        self.login()
        r=self.client.post('/api/capstone/plan',json={'mode':'sample'}).json
        self.assertLessEqual(r['knapsack']['total_weight'],r['capacity']); self.assertEqual(r['road_path'][0],r['depot']); self.assertIn('graph',r)
        r=self.client.post('/api/capstone/plan',json={'mode':'generate','parcels':300,'nodes':80,'capacity':120,'seed':4,'improve':True}).json
        self.assertEqual(r['parcel_count'],300); self.assertLessEqual(r['tour_length'],r['nn_length']+1e-6)
        for bad in ({'mode':'generate','parcels':99999,'nodes':50,'capacity':50,'seed':1},{'mode':'generate','parcels':'x','nodes':50,'capacity':50,'seed':1},{'mode':'nope'},{'mode':'custom','dataset':{}}):
            self.assertEqual(self.client.post('/api/capstone/plan',json=bad).status_code,400,bad)
        ds=self.client.get('/api/capstone/sample').json
        self.assertEqual(self.client.post('/api/capstone/plan',json={'mode':'custom','dataset':ds}).status_code,200)
        ds['parcels'][0]['destination']=999; self.assertEqual(self.client.post('/api/capstone/plan',json={'mode':'custom','dataset':ds}).status_code,400)
    def test_capstone_unreachable_stop(self):
        self.login(); ds=self.client.get('/api/capstone/sample').json
        ds['graph']['nodes'].append({'id':50,'x':1,'y':1}); ds['parcels'][0]['destination']=50; ds['parcels'][0]['weight']=1; ds['parcels'][0]['priority']=5
        r=self.client.post('/api/capstone/plan',json={'mode':'custom','dataset':ds}); self.assertEqual(r.status_code,400); self.assertIn('not reachable',r.json['error'])
    def test_capstone_benchmark(self):
        self.login(); r=self.client.post('/api/capstone/benchmark').json
        self.assertEqual(set(r),{'sorting','knapsack','dijkstra','tsp','pipeline'})
if __name__=='__main__': unittest.main()
