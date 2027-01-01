import unittest
from predict import MODEL,predict,priority
class TestModel(unittest.TestCase):
    def test_model_dimensions(self):
        self.assertEqual(len(MODEL["weights"]),3)
        self.assertEqual(len(MODEL["weights"][0]),9)
        self.assertEqual(len(MODEL["weights"][0][0]),32)
        self.assertEqual(len(MODEL["weights"][1][0]),16)
    def test_examples(self):
        hot=[20,10,5,2,1,1,9,3,18]
        cold=[1,0,0,75,0,0,2,0,140]
        self.assertTrue(0<predict(cold)<predict(hot)<1)
    def test_default_and_boundary(self):
        self.assertTrue(0<=predict([f["default"] for f in MODEL["features"]])<=1)
        self.assertTrue(0<=predict([f["max"] for f in MODEL["features"]])<=1)
    def test_invalid_inputs(self):
        with self.assertRaises(ValueError): predict([1,2])
        with self.assertRaises(ValueError): predict([99]+[f["default"] for f in MODEL["features"][1:]])
        with self.assertRaises(ValueError): predict([float("nan")]+[f["default"] for f in MODEL["features"][1:]])
    def test_threshold(self):
        t=MODEL["metrics"]["priority_threshold"]
        self.assertEqual(priority(t),"High priority")
        self.assertEqual(priority(t/4),"Low priority")
if __name__=="__main__": unittest.main()
