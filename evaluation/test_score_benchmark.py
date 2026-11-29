import unittest
from evaluation.score_benchmark import score,summarize
class ScoringTests(unittest.TestCase):
    def test_known_and_unknown(self):
        g={'affected_products':[{'product_id':'P','confirmed_allergen_ids':['A','B']},{'product_id':'Q','confirmed_allergen_ids':None}], 'label_verifications':[], 'required_focal_cross_contact_risks':[]}
        r={'case_id':'C','architecture':'SINGLE_AGENT','status':'COMPLETED','duration_seconds':1,'report':{'affected_products':[{'product_id':'P','confirmed_allergen_ids':['A','X']}]}}
        x=score(r,g); self.assertEqual((x['tp'],x['fp'],x['fn'],x['profiles']),(1,1,1,1)); m=summarize([x],'SINGLE_AGENT',{'C'}); self.assertEqual(m['recall'],.5); self.assertIsNone(m['cross_contact_detection'])
    def test_failure(self):
        x=score({'case_id':'C','architecture':'SINGLE_AGENT','status':'FAILED','duration_seconds':1,'report':{}},{}); m=summarize([x],'SINGLE_AGENT',set()); self.assertEqual(m['failed'],1); self.assertIsNone(m['recall'])
    def test_unpaired(self):
        m=summarize([{'case_id':'C','architecture':'MULTI_AGENT','status':'COMPLETED'}],'MULTI_AGENT',set()); self.assertEqual(m['completed'],1); self.assertIsNone(m['precision'])
