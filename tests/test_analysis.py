import pathlib
import tempfile
import unittest
from analyze import analyze,number
class Tests(unittest.TestCase):
    def test_invalid(self):
        self.assertIsNone(number('nan'))
        self.assertIsNone(number(-3))
        self.assertEqual(number('$1,000'),1000)
    def test_analytics(self):
        csv='Movie,Year,Production Budget,Worldwide Gross,Domestic Gross\nA,2020,100,200,50\nB,2021,100,50,20\nB,2021,100,50,20\nC,2021,0,20,20\n'
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/'data.csv';p.write_text(csv)
            r=analyze(p)
            self.assertEqual(r['summary']['films'],2)
            self.assertEqual(r['summary']['gross_minus_budget'],50)
            self.assertEqual(r['rows_rejected_or_duplicate'],2)
            self.assertEqual(r['summary']['share_gross_at_least_budget'],.5)
            self.assertEqual(len(r['hypothetical_sensitivity']),9)
if __name__=='__main__': unittest.main()
