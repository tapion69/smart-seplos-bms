import sys, unittest
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'smart_seplos_bms'))
from metrics import normalize, aggregate

def raw(**kw):
    d=dict(voltage=51,current=-10,battery_level=10.8,design_capacity=280,cycle_charge=30.24,pack_count=1,cell_count=16)
    d.update(kw)
    return d

def pack():
    return dict(cell_voltages=[3.18]*14+[3.17,3.19],temperature=[SimpleNamespace(value=v,kind=SimpleNamespace(name=k)) for v,k in [(22,'CELL'),(23,'CELL'),(24,'CELL'),(25,'CELL'),(26,'AMBIENT'),(27,'MOSFET')]])

class SeplosNested(unittest.TestCase):
    def test_single_pack(self):
        s=normalize(raw(packs=[pack()]))
        self.assertTrue(s['aggregate_eligible'])
        self.assertEqual(s['cell_16'],3.19)
        self.assertEqual(s['cell_min_index'],15)
        self.assertEqual(s['cell_max_index'],16)
        self.assertEqual(s['cell_delta'],20)
        self.assertEqual(s['temp_count'],6)
        self.assertEqual(s['temp_ambient'],26)
        self.assertEqual(s['temp_mosfet'],27)
        self.assertEqual(s['runtime'],10886)
    def test_two_bms(self):
        a=normalize(raw(packs=[pack()]))
        g=aggregate([a,a],2)
        self.assertTrue(g['complete'])
        self.assertEqual(g['current'],-20)
        self.assertEqual(g['design_capacity'],560)
        self.assertEqual(g['cell_delta'],20)
    def test_master_not_double_counted(self):
        s=normalize(raw(pack_count=2,packs=[pack(),pack()]))
        self.assertFalse(s['aggregate_eligible'])
        self.assertNotIn('cell_01',s)
        self.assertFalse(aggregate([s],1)['complete'])
    def test_no_fake_cells(self):
        s=normalize(raw())
        self.assertNotIn('cell_01',s)
        self.assertNotIn('temp_mosfet',s)
    def test_charging_no_runtime(self):
        s=normalize(raw(current=5,packs=[pack()]))
        self.assertNotIn('runtime',s)
    def test_legacy_flat(self):
        s=normalize(raw(**pack()))
        self.assertEqual(s['cell_16'],3.19)
    def test_bad_pack_count(self):
        s=normalize(raw(packs=[pack(),pack()]))
        self.assertFalse(s['aggregate_eligible'])
