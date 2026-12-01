"""Focused regression tests for metric thresholds and category-specific encoding."""
import unittest
from panose_rules import (validate,weight,contrast,proportion,letterform,
                          stroke_variation,midline,xheight,suggest)


class Rules(unittest.TestCase):
    def test_weight_uses_measurements_not_css(self):
        self.assertEqual(weight(700,100),6)
        self.assertEqual(weight(750,100),5)
        self.assertEqual(weight(3500,100),2)
        self.assertEqual(weight(190,100),11)

    def test_contrast_boundaries(self):
        self.assertEqual(contrast(80,100),3)
        self.assertEqual(contrast(81,100),2)
        self.assertEqual(contrast(8,100),9)
        with self.assertRaises(ValueError): contrast(120,100)
        with self.assertRaises(ValueError): contrast(0,100)

    def test_no_monospaced_from_shape_ratio(self):
        self.assertEqual(proportion(1,.75,False),3)
        self.assertEqual(proportion(1,.75,True),9)
        self.assertEqual(proportion(.9,.75,False),5)
        self.assertEqual(proportion(2.1,.75,False),8)
        self.assertEqual(proportion(1,.95,False),1)
        with self.assertRaises(ValueError): proportion(1,.75,None)

    def test_letterform_slant_and_offcenter(self):
        self.assertEqual(letterform(.707,.5,90),2)
        self.assertEqual(letterform(.707,.5,80),9)
        self.assertEqual(letterform(.707,.7,90),7)
        self.assertEqual(letterform(.95,.5,90),8)

    def test_stroke_variation(self):
        self.assertEqual(stroke_variation(.96,'vertical',5),5)
        self.assertEqual(stroke_variation(.95,'vertical',5),7)
        self.assertEqual(stroke_variation(.85,'horizontal',5),10)
        self.assertEqual(stroke_variation(.90,'diagonal',5),1)
        self.assertEqual(stroke_variation(.90,'diagonal',2),2)

    def test_midline_and_xheight(self):
        self.assertEqual(midline(1000,500,300,'pointed'),3)
        self.assertEqual(midline(1000,500,490,'trimmed'),8)
        self.assertEqual(xheight(1000,500,False),2)
        self.assertEqual(xheight(1000,660,False),3)
        self.assertEqual(xheight(1000,661,True),7)

    def test_family_specific_validation(self):
        validate([2,11,5,4,3,5,4,2,3,4])
        validate([3,5,5,2,4,2,5,2,2,4])
        validate([4,2,5,5,3,16,2,2,2,2])
        validate([5,10,1,2,1,0,0,0,0,0])
        for bad in ([2]*9,[True]*10,[2,16,5,4,3,5,4,2,3,4],
                    [5,10,5,2,1,0,0,0,0,0],[2,11,5,4,2,5,4,2,3,4],
                    [0,11,5,4,3,5,4,2,3,4]):
            with self.assertRaises(ValueError): validate(bad)

    def test_unknown_stays_unknown(self):
        result=suggest({'cap_height':700,'e_stem':100})
        self.assertEqual(result['values'][2],6)
        self.assertIsNone(result['values'][1])
        self.assertIsNone(result['values'][9])
        self.assertEqual(suggest({})['pending_positions'],list(range(2,11)))


if __name__=='__main__': unittest.main()
