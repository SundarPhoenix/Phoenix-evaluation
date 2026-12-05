import unittest,sqlite3
from engine import init,create,add_cr_communication,cr_communications,get_cr_communication_attachment,search_change_records,shared_component_conflicts
class TestCRControls(unittest.TestCase):
    def setUp(self):
        self.c=sqlite3.connect(':memory:');self.c.row_factory=sqlite3.Row;self.c.execute('PRAGMA foreign_keys=ON');init(self.c)
        self.a=create(self.c,'Carton refresh', 'pm1','agency1','market1','tech1','qa1',['Carton'])
        self.b=create(self.c,'Carton market update','pm1','agency1','market1','tech1','qa1',['Carton'])
    def tearDown(self):self.c.close()
    def test_search(self):
        self.assertEqual(len(search_change_records(self.c,'Carton')),2)
        self.assertEqual(len(search_change_records(self.c,f'CR-PHX-{self.a:04d}')),1)
        self.assertEqual(len(search_change_records(self.c,'CO-0002')),1)
    def test_communications(self):
        k=add_cr_communication(self.c,self.a,'pm1','Requester instruction','Revise leaflet','Requester asks for clarification',('request.pdf',b'%PDF-1.4\nsynthetic'))
        self.assertEqual(len(cr_communications(self.c,self.a)),1)
        self.assertEqual(get_cr_communication_attachment(self.c,k)['filename'],'request.pdf')
        self.assertEqual(self.c.execute("SELECT COUNT(*) FROM audit WHERE event='CR_COMMUNICATION_ADDED'").fetchone()[0],1)
        with self.assertRaises(PermissionError):add_cr_communication(self.c,self.a,'pm2','Other','Test','Test')
    def test_parallel(self):
        self.assertEqual(len(shared_component_conflicts(self.c,self.a)),1)
        self.assertEqual(shared_component_conflicts(self.c,self.a)[0]['Other CR'],f'CR-PHX-{self.b:04d}')
if __name__=='__main__':unittest.main()
