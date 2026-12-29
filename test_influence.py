import unittest
from influence import investigate

class InfluenceTests(unittest.TestCase):
    def setUp(self):
        self.rows = [dict(id="A",effect=1,weight_percent=20),
                     dict(id="B",effect=2,weight_percent=40),
                     dict(id="C",effect=4,weight_percent=40)]

    def test_individual_and_joint_omissions(self):
        single=investigate(self.rows,["A"])
        self.assertAlmostEqual(single["reconstructed"],2.6)
        self.assertAlmostEqual(single["remaining"],3)
        self.assertAlmostEqual(single["shift"],.4)
        joint=investigate(self.rows,["A","C"])
        self.assertEqual(joint["published_weight_percent"],60)
        self.assertEqual(joint["remaining"],2)

    def test_complete_table_and_valid_ids(self):
        for omit in [[],["D"],["A","B","C"]]:
            with self.assertRaises(ValueError):investigate(self.rows,omit)
        for change in [dict(effect=float('nan')),dict(weight_percent=0),dict(id="B"),dict(weight_percent=2)]:
            with self.assertRaises(ValueError):investigate([dict(self.rows[0],**change)]+self.rows[1:],["C"])
