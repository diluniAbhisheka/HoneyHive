import unittest
from .case_evidence import build_evidence

class EvidenceTests(unittest.TestCase):
    def test_supplier(self):
        r = build_evidence({'trigger_type':'supplier_change','ingredient_id':'ING-007','new_specification':'SUP-005_ING-007_v1.txt'})
        self.assertEqual([p['product_id'] for p in r['products']], ['PRD-002'])
        self.assertEqual(len(r['specifications']), 1)
        self.assertTrue(r['missing_evidence'])
    def test_substitution(self):
        r = build_evidence({'trigger_type':'substitution','product_id':'PRD-001','ingredient_id':'ING-004','substitute_id':'ING-011'})
        self.assertNotIn('ING-004',r['proposed_recipes'][0]['ingredient_ids'])
        self.assertIn('ING-004',r['recipes'][0]['ingredient_ids'])
        self.assertEqual(r['substitution_rules'][0]['substitution_id'],'SUB-004')
    def test_new(self):
        r = build_evidence({'trigger_type':'new_product','product_id':'NEW-001','recipe_ingredient_ids':['ING-001','ING-007'],'production_line_id':'LINE-001'})
        collected_ids = {
            ingredient["ingredient_id"]
            for ingredient in r["ingredients"]
        }

        expected_ids = {
            ingredient_id
            for recipe in (
                r["recipes"]
                + r["proposed_recipes"]
                + r["shared_line_recipes"]
            )
            for ingredient_id in recipe["ingredient_ids"]
        }

        self.assertEqual(collected_ids, expected_ids)

        self.assertEqual(
            len(r["recipes"][0]["ingredient_ids"]),
            2
        )

        self.assertGreater(
            len(r["shared_line_recipes"]),
            0
        )
        self.assertEqual(len(r['production_lines']),1)
        self.assertTrue(r['missing_evidence'])

if __name__ == '__main__': unittest.main()
