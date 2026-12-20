import sys, unittest, uuid, tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import engine,server
class ShopTests(unittest.TestCase):
 def setUp(self):
  self.sid=str(uuid.uuid4())
 def test_catalog(self):self.assertGreaterEqual(len(engine.PRODUCTS),20)
 def test_cable_search(self):self.assertEqual(engine.rank('I need a 20-meter electrical cable')[0]['category'],'Cables')
 def test_russian_socket(self):self.assertEqual(engine.rank('Мне нужна розетка с защитой IP44')[0]['id'],'SOC-402')
 def test_kazakh_cable(self):self.assertEqual(engine.rank('Маған кабель керек')[0]['category'],'Cables')
 def test_quantity(self):self.assertEqual(engine.quantity('Need 20 meters of cable'),(20,'m'))
 def test_no_mutation_before_confirmation(self):
  r=server.chat(self.sid,'Add 20 meters of CAB-101 to cart');self.assertEqual(server.cart(self.sid)['count'],0);self.assertIn('pending',r)
 def test_yes_does_not_commit(self):
  server.chat(self.sid,'Add CAB-101 to cart');r=server.chat(self.sid,'yes');self.assertEqual(server.cart(self.sid)['count'],0);self.assertIn('pending',r)
 def test_reject_invalid_confirmation(self):
  server.chat(self.sid,'Add CAB-101 to cart');result,err=server.confirm(self.sid,'fake');self.assertIsNone(result);self.assertTrue(err);self.assertEqual(server.cart(self.sid)['count'],0)
 def test_valid_confirmation_exactly_once(self):
  r=server.chat(self.sid,'Add 20 meters of CAB-101 to cart');result,err=server.confirm(self.sid,r['pending']['token']);self.assertIsNone(err);self.assertEqual(result['cart']['count'],20);again,err=server.confirm(self.sid,r['pending']['token']);self.assertIsNone(again);self.assertEqual(server.cart(self.sid)['count'],20)
 def test_cancel(self):
  server.chat(self.sid,'Add CAB-101 to cart');server.chat(self.sid,'no');self.assertIsNone(server.pending_for(self.sid))
 def test_out_of_stock(self):self.assertEqual(server.chat(self.sid,'Add CAB-104 to cart')['intent'],'out_of_stock')
 def test_specifications(self):self.assertEqual(server.chat(self.sid,'Specifications of BRK-301')['intent'],'specifications')
 def test_session_validation(self):self.assertIsNone(server.clean_sid('not-a-session'))
if __name__=='__main__':unittest.main()
