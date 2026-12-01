import math
import unittest
from anatomy import measure, consensus

class AnatomyTests(unittest.TestCase):
 def test_vertical_height_not_length(self):
  m=measure({'sample':'s','cap_h':{'lower':[10,20],'upper':[360,720]}})
  self.assertEqual(m['cap_height'],700)
  self.assertAlmostEqual(m['slant_from_baseline'],63.4349488229)
 def test_perpendicular_oblique_stem(self):
  m=measure({'sample':'s','e_stem':{'left':[0,0],'right':[100,0],'axis_from':[0,0],'axis_to':[1,1]}})
  self.assertAlmostEqual(m['e_stem'],100/math.sqrt(2))
 def test_x_uses_explicit_baseline(self):
  self.assertEqual(measure({'sample':'s','x':{'baseline':-20,'upper_left':[1,480]}})['x_height'],500)
 def test_missing_stays_missing(self):
  self.assertEqual(measure({'sample':'s'}),{})
 def test_missing_sample(self):
  with self.assertRaises(ValueError):measure({})
 def test_bad_point(self):
  for v in [True,float('nan'),float('inf')]:
   with self.assertRaises(ValueError):measure({'sample':'s','cap_h':{'lower':[0,0],'upper':[v,700]}})
 def test_zero_axis(self):
  with self.assertRaises(ValueError):measure({'sample':'s','e_stem':{'left':[0,0],'right':[100,0],'axis_from':[1,1],'axis_to':[1,1]}})
 def test_inverted_height(self):
  with self.assertRaises(ValueError):measure({'sample':'s','cap_h':{'lower':[0,700],'upper':[0,0]}})
 def test_crossed_boundary_abstains(self):
  c=consensus([{'cap_height':700,'e_stem':70},{'cap_height':700,'e_stem':71}])
  self.assertEqual(c['values'][2],0);self.assertEqual(c['unstable'][0]['alternatives'],[4,5])
 def test_stable_does_not_claim_confidence(self):
  c=consensus([{'cap_height':700,'e_stem':80},{'cap_height':700,'e_stem':81}]);self.assertEqual(c['values'][2],5);self.assertEqual(c['unstable'],[]);self.assertNotIn('confidence',c)
 def test_partial_alternative_not_ignored(self):
  c=consensus([{'cap_height':700,'e_stem':70},{}]);self.assertIsNone(c['values'][2]);self.assertEqual(len(c['unstable']),1)
 def test_empty_alternatives(self):
  with self.assertRaises(ValueError):consensus([])

if __name__=='__main__':unittest.main()
