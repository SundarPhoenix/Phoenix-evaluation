import unittest,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mde import master,all_components,proposal
from engine import connect,init,create,save_mde,mde_info,inbox,claim,submit_proof,act,co_info
from seed_sandbox import pdf

class IntegrationTests(unittest.TestCase):
    def test_master_and_impact_to_cr_to_qc(self):
        md=master()
        self.assertGreaterEqual(len(md['Brands']),20)
        self.assertIn('Blister',all_components(md))
        components=['Carton','Tube','Blister']
        impact,prop,diag=proposal(md,'Zolpanta','Malaysia','Text/content change',['English'],components)
        self.assertEqual(len(impact['components']),3)
        with tempfile.TemporaryDirectory() as td:
            c=connect(Path(td)/'test.sqlite');init(c)
            cr=create(c,'fictional','pm2','agency2','market3','tech1','qa2',components)
            save_mde(c,cr,'pm2','Zolpanta','Malaysia','Text/content change',['English'],impact,prop,'PM confirmed')
            self.assertIsNotNone(mde_info(c,cr))
            self.assertEqual(len(inbox(c,'agency2')),3)
            self.assertEqual(len(inbox(c,'market3')),0)
            co=inbox(c,'agency2')[0]['co_id']
            claim(c,co,'agency2');submit_proof(c,co,'agency2','P1.pdf',pdf('proof'))
            self.assertEqual(co_info(c,co)['stage'],'PM_QC')
            self.assertEqual(len(inbox(c,'pm2')),1)
            self.assertEqual(len(inbox(c,'market3')),0)
            self.assertEqual(len(inbox(c,'tech1')),0)
            self.assertEqual(len(inbox(c,'agency2')),2)
    def test_original_master_mapping_exceptions_visible(self):
        md=master()
        _,prop,diag=proposal(md,'Zolpanta','Malaysia','Text/content change',['English'],['Carton','Blister'])
        self.assertIn('agency_by_component',prop)
        self.assertTrue(any('PM confirmation' in s or 'needs PM confirmation' in s for s in diag))

if __name__=='__main__':unittest.main()
