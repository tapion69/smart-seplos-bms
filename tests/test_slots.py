import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'smart_seplos_bms'))
from slots import select_devices, display_name

A='AA:BB:CC:DD:EE:01'
B='AA:BB:CC:DD:EE:02'
C='AA:BB:CC:DD:EE:03'

class SlotTests(unittest.TestCase):
    def test_auto(self):
        self.assertEqual(select_devices({}, {A:'old'}),({A:'old'},{},set(),False))
    def test_manual_overrides_discovery_and_legacy(self):
        known,names,allowed,strict=select_devices({'auto_discover':True,'mac_addresses':[C],'slot_1_address':A.lower(),'slot_2_address':B}, {C:'other'})
        self.assertEqual(list(known),[A,B])
        self.assertEqual(allowed,{A,B})
        self.assertTrue(strict)
        self.assertEqual(names[B],'Batterie 2')
    def test_disabled(self):
        known,names,allowed,strict=select_devices({'slot_1_address':A,'slot_1_enabled':False,'slot_2_address':B},{A:'old'})
        self.assertEqual(allowed,{B})
    def test_all_disabled(self):
        with self.assertRaises(ValueError): select_devices({'slot_1_address':A,'slot_1_enabled':False},{})
    def test_duplicate(self):
        with self.assertRaises(ValueError): select_devices({'slot_1_address':A,'slot_2_address':A.lower()},{})
    def test_invalid(self):
        with self.assertRaises(ValueError): select_devices({'slot_1_address':'wrong'},{})
    def test_legacy(self):
        known,names,allowed,strict=select_devices({'mac_addresses':[A.lower()]},{A:'old',B:'other'})
        self.assertEqual(known,{A:'old'})
        self.assertEqual(allowed,{A})
        self.assertTrue(strict)
    def test_no_devices(self):
        with self.assertRaises(ValueError): select_devices({'auto_discover':False},{})
    def test_names(self):
        self.assertEqual(display_name(A,{A:'SP18B'},{A:'Garage'}),'Garage')
        self.assertEqual(display_name(A,{A:'SP18B'},{}),'Seplos SP18B')
