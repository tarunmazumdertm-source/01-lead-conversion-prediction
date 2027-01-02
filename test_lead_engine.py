import unittest,json
from unittest.mock import patch
from collections import Counter
import pandas as pd
from lead_engine import *
from ai_client import discover, AIError
class Tests(unittest.TestCase):
    def setUp(self):
        self.p=Profile();self.r=dict(id="C1",company="Fictional supplier",industry="Automotive",products="car audio, autoradio",customer_type="distributor",country="Germany",city="Berlin",description="Offers car audio equipment",signals="wholesale, imports",website="",source_url="")
    def test_exact(self):self.assertEqual(score(self.r,self.p)["score"],100)
    def test_generic(self):self.assertLessEqual(score(dict(self.r,products="Cars",description="Generic dealership"),self.p)["score"],59)
    def test_negative(self):self.assertEqual(local_assess(dict(self.r,products="No car audio",description="Only tyres"),self.p)["product"]["status"],"mismatch")
    def test_wrong_country(self):self.assertLessEqual(score(dict(self.r,country="Austria"),self.p)["score"],39)
    def test_unknown_country(self):self.assertLessEqual(score(dict(self.r,country=""),self.p)["score"],69)
    def test_exclusion(self):self.assertEqual(score(dict(self.r,description="Car rental"),self.p)["score"],0)
    def test_german(self):self.assertGreaterEqual(score(dict(self.r,products="Autoradio",country="Deutschland",description="Fachhändler für Autoradio"),self.p)["score"],90)
    def test_duplicates(self):self.assertEqual(len(normalize_df(pd.DataFrame([self.r,self.r,dict(self.r,company="")]))),1)
    def test_weights(self):
        with self.assertRaises(ValueError):validate(Profile(weights={k:10 for k in LABELS}))
    def test_invented_evidence(self):self.assertEqual(sanitize_ai(dict(self.r,products="",description=""),self.p,{"product":{"status":"match","evidence":"invented product","reason":"made up"}})["product"]["status"],"unknown")
    def test_formula(self):self.assertIn("'=1+1",export_csv([score(dict(self.r,company="=1+1"),self.p)]).decode("utf-8-sig"))
    def test_10k(self):
        rows=rank(normalize_df(demo(10000)),self.p);self.assertEqual(len(rows),10000);self.assertFalse(any(r["score"]>=90 and "Demo Business" in r["company"] for r in rows));self.assertTrue(any(r["score"]>=90 for r in rows));print("Synthetic results:",Counter(r["tier"] for r in rows))
    def test_citation_filter(self):
        rows=[dict(self.r,source_url="https://example.com/audio"),dict(self.r,company="Unsupported vendor",source_url="https://unverified.example")]
        with patch("ai_client.openai",return_value=(json.dumps({"companies":rows}),[{"url":"https://example.com/audio","title":"Audio"}])):
            keep,cites=discover("test-key","model",self.p,5);self.assertEqual(len(keep),1)
    def test_missing_citations(self):
        with patch("ai_client.openai",return_value=('{"companies":[]}',[])):
            with self.assertRaises(AIError):discover("test-key","model",self.p,5)
if __name__=="__main__":unittest.main()
