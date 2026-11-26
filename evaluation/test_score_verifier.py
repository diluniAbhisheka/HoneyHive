import unittest
from .score_verifier import profiles, ratio


def example(expected, before, after, architecture='MULTI_AGENT', include_label=True):
    gold = {'affected_products': [{'product_id': 'P', 'confirmed_allergen_ids': expected}],
            'label_verifications': [{'product_id': 'P', 'label_id': 'L'}]}
    upstream = {'affected_products': [{'product_id': 'P', 'confirmed_allergen_ids': before}]}
    report = dict(upstream, agent1_output={'result': upstream}, label_verifications=[])
    if include_label:
        report['label_verifications'].append({'product_id': 'P', 'label_id': 'L', 'expected_confirmed_allergen_ids': after})
    return profiles({'architecture': architecture, 'report': report}, gold)


class VerifierScoringTests(unittest.TestCase):
    def test_full_recovery(self):
        c = example(['A','B'], ['A'], ['A','B'])
        self.assertEqual((c['upstream_misses'], c['recovered'], c['fn'], c['exact']), (1,1,0,1))

    def test_partial_recovery(self):
        c = example(['A','B','C'], ['A'], ['A','B'])
        self.assertEqual((c['upstream_misses'], c['recovered'], c['fn']), (2,1,1))

    def test_no_omissions(self):
        c = example(['A'], ['A'], ['A'])
        self.assertIsNone(ratio(c['recovered'], c['upstream_misses']))

    def test_newly_missed(self):
        c = example(['A','B'], ['A'], ['B'])
        self.assertEqual((c['recovered'], c['newly_missed'], c['fn']), (1,1,1))

    def test_unknown_reference(self):
        c = example(None, ['A'], ['B'])
        self.assertTrue(all(v == 0 for v in c.values()))

    def test_missing_label(self):
        c = example(['A'], ['A'], [], include_label=False)
        self.assertEqual((c['fn'], c['exact'], c['newly_missed']), (1,0,1))

    def test_false_positive(self):
        c = example(['A'], ['A'], ['A','B'])
        self.assertEqual((c['tp'], c['fp'], c['exact']), (1,1,0))

    def test_single_agent(self):
        c = example(['A'], ['A'], ['A'], architecture='SINGLE_AGENT')
        self.assertEqual((c['tp'], c['exact']), (1,1))

    def test_missing_empty_profile_not_exact(self):
        c = example([], [], [], include_label=False)
        self.assertEqual(c['exact'], 0)

if __name__ == '__main__':
    unittest.main()
