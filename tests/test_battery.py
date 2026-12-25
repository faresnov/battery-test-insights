import csv
import tempfile
import unittest
from pathlib import Path
import battery as b

class TestTelemetry(unittest.TestCase):
    def test_integral_and_missing_intervals(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"demo.csv"
            with p.open("w",newline="",encoding="utf-8") as f:
                w=csv.writer(f);w.writerow(b.FIELDS)
                for row in [("demo",0,4,2,20),("demo",5,4,2,20),("demo",5,4,2,20),("demo",20,4,2,20),("demo",25,4,2,20)]:
                    w.writerow(row)
            r=b.summarize(p,10)["runs"][0]
            self.assertEqual(r["gaps"],1)
            self.assertEqual(r["duplicate_timestamps"],1)
            self.assertEqual(r["integrated_s"],10)
            self.assertAlmostEqual(r["signed_ah"],20/3600,places=5)
            self.assertAlmostEqual(r["signed_wh"],80/3600,places=5)
            self.assertEqual(r["coverage_pct"],40.0)
    def test_synthetic_generation(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"demo.csv";b.generate(p)
            report=b.summarize(p)
            self.assertEqual(len(report["runs"]),3)
            self.assertEqual(report["invalid_rows"],0)
            self.assertEqual(report["runs"][1]["gaps"],1)
    def test_directional_integral_and_finite_threshold(self):
        p,n=b.split_integral(-2,2,4)
        self.assertAlmostEqual(p,2/3600)
        self.assertAlmostEqual(n,2/3600)
        with tempfile.TemporaryDirectory() as d:
            sample=Path(d)/"demo.csv"; report=Path(d)/"report.html"
            b.generate(sample)
            with self.assertRaises(ValueError): b.summarize(sample,float("nan"))
            result=b.summarize(sample)
            self.assertEqual(len(result["runs"][1]["excluded_intervals"]),1)
            b.render(result,report)
            self.assertIn("Excluded intervals",report.read_text(encoding="utf-8"))
if __name__=="__main__":unittest.main()
