import sys, unittest
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'smart_seplos_bms'))
from metrics import normalize, aggregate, integrate, candidate

def sample(**kw):
    return normalize(dict(voltage=52,current=10,battery_level=80,design_capacity=280,cycle_charge=224,cell_voltages=[3.25,3.26,3.24],temperature=[SimpleNamespace(value=25),SimpleNamespace(value=28)],problem=False,**kw))
class Metrics(unittest.TestCase):
    def test_names(self):
        for name in ('SP18B2401120093','SP18B2401150204','BP00','CSY123'): self.assertTrue(candidate(name))
        self.assertFalse(candidate('SP18S123'))
    def test_sample(self):
        s=sample(); self.assertEqual(s['power'],520); self.assertEqual(s['cell_delta'],20); self.assertEqual(s['cell_min_index'],3); self.assertEqual(s['cell_max_index'],2); self.assertEqual(s['temperature'],26.5); self.assertEqual(s['remaining_energy'],11.648)
    def test_bad_values(self):
        for bad in (float('nan'),-1,101):
            with self.assertRaises(ValueError): normalize(dict(voltage=52,current=2,battery_level=bad))
    def test_weighted(self):
        a=sample(); b=dict(a,design_capacity=140,battery_level=20,current=-5,power=-260)
        g=aggregate([a,b],2); self.assertEqual(g['battery_level'],60); self.assertEqual(g['current'],5); self.assertEqual(g['power'],260)
    def test_missing(self):
        g=aggregate([sample()],2); self.assertFalse(g['complete']); self.assertNotIn('battery_level',g)
    def test_master(self):
        self.assertFalse(aggregate([sample(pack_count=2),sample()],2)['complete'])
    def test_unknown_capacity(self):
        a=sample(); del a['design_capacity']; self.assertNotIn('battery_level',aggregate([a],1))
    def test_zero_devices(self): self.assertFalse(aggregate([],0)['complete'])
    def test_charge(self): self.assertEqual(integrate((0,1000),3600,1000,3600),(1,0))
    def test_discharge(self): self.assertEqual(integrate((0,-1000),3600,-1000,3600),(0,1))
    def test_sign_crossing(self): self.assertEqual(integrate((0,-1000),3600,1000,3600),(.25,.25))
    def test_gap(self): self.assertEqual(integrate((0,1000),3600,1000,180),(0,0))
    def test_restart(self): self.assertEqual(integrate(None,3600,1000,180),(0,0))
if __name__=='__main__': unittest.main()
