"""Phase 4 tests: python test_ds.py"""
import itertools, random, unittest
import ds


def brute(items, cap):
    best = 0
    for r in range(len(items) + 1):
        for c in itertools.combinations(items, r):
            if sum(i['weight'] for i in c) <= cap + 1e-9:
                best = max(best, sum(i['value'] for i in c))
    return best


class Phase4Tests(unittest.TestCase):
    ITEMS = [{'tracking_no': 'A', 'weight': 5, 'value': 60}, {'tracking_no': 'B', 'weight': 3, 'value': 50},
             {'tracking_no': 'C', 'weight': 4, 'value': 70}, {'tracking_no': 'D', 'weight': 2, 'value': 30}]

    def test_dp_basic(self):
        v, sel = ds.knapsack_01(self.ITEMS, 9)
        self.assertEqual(v, 150)
        self.assertLessEqual(sum(i['weight'] for i in sel), 9)

    def test_dp_fractional_weights_never_overload(self):
        items = [{'weight': 2.9, 'value': 10}, {'weight': 2.9, 'value': 10}]
        v, sel = ds.knapsack_01(items, 5)
        self.assertEqual((v, len(sel)), (10, 1))

    def test_edge_cases(self):
        for fn in (ds.knapsack_01, ds.greedy_load, lambda i, c: ds.backtrack_load(i, c)[:2]):
            self.assertEqual(fn([], 10)[0], 0)
            self.assertEqual(fn(self.ITEMS, 0)[0], 0)
            self.assertEqual(fn(self.ITEMS, 1)[0], 0)      # nothing fits

    def test_greedy_can_be_suboptimal_dp_not(self):
        items = [{'weight': 1, 'value': 30}, {'weight': 5, 'value': 100}, {'weight': 5, 'value': 100}]
        self.assertEqual(ds.greedy_load(items, 10)[0], 130)
        self.assertEqual(ds.knapsack_01(items, 10)[0], 200)

    def test_dp_and_backtracking_match_bruteforce(self):
        random.seed(1)
        for _ in range(40):
            items = [{'weight': round(random.uniform(0.5, 8), 1), 'value': random.randint(10, 200)}
                     for _ in range(random.randint(1, 10))]
            cap = round(random.uniform(1, 25), 1)
            expected = brute(items, cap)
            self.assertEqual(ds.knapsack_01(items, cap)[0], expected)
            self.assertEqual(ds.backtrack_load(items, cap)[0], expected)
            g = ds.greedy_load(items, cap)
            self.assertLessEqual(g[0], expected)
            self.assertLessEqual(sum(i['weight'] for i in g[1]), cap + 1e-9)

    def test_compare(self):
        r = ds.compare_load_algorithms(self.ITEMS, 9)
        self.assertEqual(len(r), 3)
        self.assertEqual(r[0]['value'], r[2]['value'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
