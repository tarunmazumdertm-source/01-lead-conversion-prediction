import unittest,json
from unittest.mock import patch
from collections import Counter
import pandas as pd
from lead_engine import *
from ai_client import discover, AIError
class Tests(unittest.TestCase):
    def setUp(self):
        self.p=example_profile();self.r=dict(id="C1",company="Fictional supplier",industry="business services",products="workflow automation, process management",customer_type="distributor",country="Germany",city="Berlin",description="Offers workflow automation",signals="supplier partnerships, B2B",website="",source_url="")
    def test_blank_profile(self):
        p=Profile()
        self.assertEqual(p.offering,"")
        self.assertEqual(p.country,"")
        with self.assertRaises(ValueError):validate(p)
    def test_multiple_industries(self):
        for p in [
            Profile(offering="Specialty coffee",product_terms="coffee beans",industries="hospitality",customer_types="wholesaler",country="France",buying_signals="distribution"),
            Profile(offering="Industrial pumps",product_terms="centrifugal pumps",industries="industrial engineering",customer_types="distributor",country="Canada",cities="Toronto",buying_signals="supplier partners"),
            Profile(offering="Cloud advisory",product_terms="cloud migration",industries="IT services",customer_types="integrator",country="Japan",buying_signals="B2B"),
        ]:
            rows=rank(normalize_df(demo(1000,profile=p)),p)
            self.assertEqual(len(rows),1000)
            self.assertTrue(any(r["score"]>=90 for r in rows))
            self.assertFalse(any(r["score"]>=90 and "Demo Business" in r["company"] for r in rows))
            self.assertEqual(rows[0]["country"],p.country)
    def test_exact(self):self.assertEqual(score(self.r,self.p)["score"],100)
    def test_generic(self):self.assertLessEqual(score(dict(self.r,products="Office furniture",description="Generic supplier"),self.p)["score"],59)
    def test_negative(self):self.assertEqual(local_assess(dict(self.r,products="No workflow automation",description="Only office furniture"),self.p)["product"]["status"],"mismatch")
    def test_wrong_country(self):self.assertLessEqual(score(dict(self.r,country="Austria"),self.p)["score"],39)
    def test_unknown_country(self):self.assertLessEqual(score(dict(self.r,country=""),self.p)["score"],69)
    def test_exclusion(self):self.assertEqual(score(dict(self.r,description="consumer-only retail"),self.p)["score"],0)
    def test_german(self):self.assertGreaterEqual(score(dict(self.r,products="workflow automation",country="Deutschland",description="Anbieter für workflow automation"),self.p)["score"],90)
    def test_duplicates(self):self.assertEqual(len(normalize_df(pd.DataFrame([self.r,self.r,dict(self.r,company="")]))),1)
    def test_weights(self):
        with self.assertRaises(ValueError):validate(Profile(**{**asdict(self.p),"weights":{k:10 for k in LABELS}}))
    def test_invented_evidence(self):self.assertEqual(sanitize_ai(dict(self.r,products="",description=""),self.p,{"product":{"status":"match","evidence":"invented product","reason":"made up"}})["product"]["status"],"unknown")
    def test_formula(self):self.assertIn("'=1+1",export_csv([score(dict(self.r,company="=1+1"),self.p)]).decode("utf-8-sig"))
    def test_10k(self):
        rows=rank(normalize_df(demo(10000)),self.p);self.assertEqual(len(rows),10000);self.assertFalse(any(r["score"]>=90 and "Demo Business" in r["company"] for r in rows));self.assertTrue(any(r["score"]>=90 for r in rows));print("Synthetic results:",Counter(r["tier"] for r in rows))
    def test_citation_filter(self):
        rows=[dict(self.r,source_url="https://example.com/service"),dict(self.r,company="Unsupported vendor",source_url="https://unverified.example")]
        with patch("ai_client.openai",return_value=(json.dumps({"companies":rows}),[{"url":"https://example.com/service","title":"Services"}])):
            keep,cites=discover("test-key","model",self.p,5);self.assertEqual(len(keep),1)
    def test_missing_citations(self):
        with patch("ai_client.openai",return_value=('{"companies":[]}',[])):
            with self.assertRaises(AIError):discover("test-key","model",self.p,5)
if __name__=="__main__":unittest.main()
