import tempfile,unittest
from pathlib import Path
from engine import connect,init,create,notifications,claim,submit_proof,inbox
PDF=b'%PDF-1.4\nsynthetic demo\n'
class NotificationTests(unittest.TestCase):
 def test_proof_handoff_notifies_pm(self):
  with tempfile.TemporaryDirectory() as d:
   c=connect(Path(d)/'t.db');init(c)
   cr=create(c,'Test','pm1','agency1','market1','tech1','qa1',['Carton','Tube'],briefs={'Carton':('brief.pdf',PDF),'Tube':('brief.pdf',PDF)})
   self.assertEqual(len(notifications(c,'agency1')),2)
   co=c.execute('SELECT id FROM co WHERE cr_id=? ORDER BY id',(cr,)).fetchone()[0]
   claim(c,co,'agency1');submit_proof(c,co,'agency1','p1.pdf',PDF)
   self.assertEqual(len(inbox(c,'pm1')),1)
   self.assertEqual(len(inbox(c,'market1')),0)
   self.assertTrue(any('PM QC' in n['message'] for n in notifications(c,'pm1')))
   c.close()
if __name__=='__main__': unittest.main()
