"""Regressions discovered with ad-hoc native fixtures and boundary measurements."""
import unittest
from panose_rules import *

class EdgeCases(unittest.TestCase):
    def test_exact_signed_midline_boundary(self):
        for scale in [1,10,1000,2048]:
            with self.subTest(scale=scale):
                self.assertEqual(midline(scale,.58*scale,.50*scale,'pointed'),3)
                self.assertEqual(midline(scale,.579*scale,.50*scale,'pointed'),9)
                self.assertEqual(midline(scale,.60*scale,.70*scale,'pointed'),9)
    def test_monospace_without_latin_controls(self):
        self.assertEqual(suggest({'monospaced':True})['values'][3],9)
        self.assertIsNone(suggest({'monospaced':False})['values'][3])
    def test_explicit_null_measurements(self):
        v=suggest({'o_thin':30,'o_thick':100,'speed':None,'stress':None})['values']
        self.assertEqual(v[4],6);self.assertIsNone(v[5])
    def test_geometrically_impossible_ratios(self):
        for q,z in [(1.1,.5),(.8,2),(.8,-.1),(.8,float('nan')),(.8,True)]:
            with self.subTest(q=q,z=z),self.assertRaises(ValueError):letterform(q,z,90)
        self.assertEqual(letterform(.8,0,90),7)
        self.assertEqual(letterform(.8,1,90),7)
    def test_measurement_container(self):
        for value in [[],None,'cap_height',3]:
            with self.subTest(value=value),self.assertRaises(ValueError):suggest(value)
    def test_nonfinite_and_nonpositive_measurements(self):
        for v in [float('nan'),float('inf'),-1,0,True,'700']:
            with self.subTest(v=v),self.assertRaises(ValueError):weight(v,100)
    def test_weight_all_transitions(self):
        for boundary,code in [(35,2),(18,3),(10,4),(7.5,5),(5.5,6),(4.5,7),(3.5,8),(2.5,9),(2,10)]:
            with self.subTest(boundary=boundary):
                self.assertEqual(weight(boundary*100,100),code)
                self.assertEqual(weight((boundary-.01)*100,100),code+1)
    def test_contrast_all_transitions(self):
        for boundary,lower in [(.8,3),(.65,4),(.48,5),(.3,6),(.2,7),(.15,8),(.08,9)]:
            with self.subTest(boundary=boundary):
                self.assertEqual(contrast(boundary,1),lower)
                self.assertEqual(contrast(boundary+.0001,1),lower-1)
    def test_all_letterform_boundaries(self):
        for q,code in [(.74,3),(.77,4),(.8,5),(.83,6),(.95,8)]:
            self.assertEqual(letterform(q,.5,90),code)
            self.assertEqual(letterform(q,.5,84.99),code+7)
        for angle in [85,95]:self.assertEqual(letterform(.7,.5,angle),2)
        for z in [.44,.56]:self.assertEqual(letterform(.7,z,90),2)
    def test_schema_every_field_value(self):
        seeds={2:[2,11,5,4,3,5,4,2,3,4],3:[3,5,5,2,4,2,5,2,2,4],4:[4,2,5,5,3,16,2,2,2,2],5:[5,10,1,2,1,0,0,0,0,0]}
        for kind,seed in seeds.items():
            fields=SCHEMA[str(kind)]['fields']
            for i,field in enumerate(fields[1:],1):
                for val in field['values']:
                    v=seed.copy();v[i]=int(val)
                    if kind==2 and v[4]==2:v[5]=2
                    with self.subTest(kind=kind,position=i+1,value=val):validate(v)
                v=seed.copy();v[i]=255
                with self.assertRaises(ValueError):validate(v)
    def test_symbol_reserved_slots(self):
        for position in [2,4]:
            for v in [0,2,5]:
                vector=[5,10,1,2,1,0,0,0,0,0];vector[position]=v
                with self.assertRaises(ValueError):validate(vector)
    def test_no_contrast_forces_no_variation(self):
        self.assertEqual(suggest({'o_thin':90,'o_thick':100})['values'][5],2)

if __name__=='__main__':unittest.main()
