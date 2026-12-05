import unittest,tempfile,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from engine import *
PDF=b'%PDF-1.4\nsynthetic proof\n%%EOF'
class WorkflowTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.conn=connect(Path(self.tmp.name)/'test.sqlite');init(self.conn)
  self.cr=create(self.conn,'Synthetic test','pm1','agency1','market3','tech1','qa1',['Carton','Tube'])
  self.cos=[r['id'] for r in self.conn.execute('SELECT id FROM co ORDER BY id')];self.co=self.cos[0]
  with self.conn: save_doc(self.conn,self.co,0,'BRIEF','brief.pdf',PDF,'pm1')
 def tearDown(self): self.conn.close();self.tmp.cleanup()
 def test_handoff_and_role_isolation(self):
  self.assertEqual(len(inbox(self.conn,'agency1')),2)
  claim(self.conn,self.co,'agency1');submit_proof(self.conn,self.co,'agency1','P1.pdf',PDF)
  self.assertEqual(co_info(self.conn,self.co)['stage'],'PM_QC')
  self.assertEqual(len(inbox(self.conn,'pm1')),1)
  self.assertEqual(len(inbox(self.conn,'market3')),0)
  with self.assertRaises(PermissionError):claim(self.conn,self.co,'market3')
  claim(self.conn,self.co,'pm1');act(self.conn,self.co,'pm1','approve')
  self.assertEqual(co_info(self.conn,self.co)['stage'],'REVIEW')
  self.assertEqual(len(inbox(self.conn,'market3')),1)
  self.assertEqual(len(inbox(self.conn,'tech1')),1)
  with self.assertRaises(PermissionError):claim(self.conn,self.co,'market1')
  claim(self.conn,self.co,'tech1');act(self.conn,self.co,'tech1','approve')
  self.assertEqual(co_info(self.conn,self.co)['stage'],'REVIEW')
  claim(self.conn,self.co,'market3');act(self.conn,self.co,'market3','approve')
  self.assertEqual(co_info(self.conn,self.co)['stage'],'PM_REVIEW_GATE')
  claim(self.conn,self.co,'pm1');act(self.conn,self.co,'pm1','approve')
  self.assertEqual(co_info(self.conn,self.co)['stage'],'FORMAL')
  claim(self.conn,self.co,'market3');act(self.conn,self.co,'market3','approve')
  self.assertEqual(co_info(self.conn,self.co)['stage'],'FORMAL')
  claim(self.conn,self.co,'tech1');act(self.conn,self.co,'tech1','approve')
  self.assertEqual(co_info(self.conn,self.co)['stage'],'QA')
  claim(self.conn,self.co,'qa1');act(self.conn,self.co,'qa1','approve')
  self.assertEqual(co_info(self.conn,self.co)['stage'],'PM_RELEASE')
  claim(self.conn,self.co,'pm1');act(self.conn,self.co,'pm1','approve')
  self.assertEqual(co_info(self.conn,self.co)['stage'],'RELEASED')
  self.assertEqual(co_info(self.conn,self.cos[1])['stage'],'AGENCY')
 def test_rejection_version_retention(self):
  claim(self.conn,self.co,'agency1');submit_proof(self.conn,self.co,'agency1','P1.pdf',PDF)
  claim(self.conn,self.co,'pm1');act(self.conn,self.co,'pm1','reject','Wrong text',('marked.pdf',PDF))
  self.assertEqual(co_info(self.conn,self.co)['stage'],'AGENCY')
  claim(self.conn,self.co,'agency1');submit_proof(self.conn,self.co,'agency1','P2.pdf',PDF+b'new')
  self.assertEqual(co_info(self.conn,self.co)['proof_version'],2)
  self.assertEqual(len(documents(self.conn,self.co)),4)
 def test_no_cross_role_or_fake_tasks(self):
  self.assertEqual(len(inbox(self.conn,'pm2')),0)
  with self.assertRaises(PermissionError):claim(self.conn,self.co,'pm1')
  with self.assertRaises(ValueError):act(self.conn,self.co,'agency1','approve')
 def test_invalid_account_mapping(self):
  with self.assertRaises(ValueError):create(self.conn,'Bad','pm1','agency1','market3','market1','qa1',['Carton'])
if __name__=='__main__':unittest.main()
