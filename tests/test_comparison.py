import unittest
import fitz
from comparison import compare_pdfs

def pdf(text):
    doc=fitz.open();p=doc.new_page();p.insert_text((72,72),text);out=doc.tobytes();doc.close();return out

class ComparisonTests(unittest.TestCase):
    def test_detects_text_change(self):
        report=compare_pdfs(pdf('Dosage 10 mg'),pdf('Dosage 20 mg'))
        self.assertIn('10',report['removed'])
        self.assertIn('20',report['added'])
        self.assertLess(report['similarity_percent'],100)
    def test_matching_text(self):
        report=compare_pdfs(pdf('Same content'),pdf('Same content'))
        self.assertEqual(report['similarity_percent'],100)
        self.assertEqual(report['removed'],[])
        self.assertEqual(report['added'],[])
if __name__=='__main__': unittest.main()
