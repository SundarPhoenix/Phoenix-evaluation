import unittest
from guest import new_session
from engine import inbox,claim,submit_proof,co_info
from seed_sandbox import pdf
class GuestTests(unittest.TestCase):
    def test_isolation_and_role_handoff(self):
        a,b=new_session(),new_session()
        try:
            co=inbox(a,'agency1')[0]['co_id']; claim(a,co,'agency1'); submit_proof(a,co,'agency1','proof.pdf',pdf('sample'))
            self.assertEqual(co_info(a,co)['stage'],'PM_QC')
            self.assertEqual(co_info(b,co)['stage'],'AGENCY')
            self.assertEqual(len(inbox(a,'pm1')),1)
        finally: a.close();b.close()
