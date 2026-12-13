import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'smart_seplos_bms'))
from advanced import decode, EIA, EIB, SPA, payload
class Registers(unittest.TestCase):
    def test_word_swap(self):
        b=bytearray(52); b[12:16]=bytes.fromhex('6d600000')
        b[32:36]=bytes.fromhex('07080000')
        b[40:42]=bytes.fromhex('0238')
        r=decode(b,0x2000,EIA,0x2014)
        self.assertEqual(r['reported_total_capacity'],280)
        self.assertEqual(r['recommended_max_discharge_current'],180)
        self.assertEqual(r['recommended_upper_voltage'],56.8)
    def test_spa(self):
        b=bytearray(212); b[26:28]=(3650).to_bytes(2,'big')
        b[58:60]=(-205).to_bytes(2,'big',signed=True)
        b[100:102]=(3281).to_bytes(2,'big')
        r=decode(b,0x1300,SPA)
        self.assertEqual(r['setting_cell_ovp_trip'],3.65)
        self.assertEqual(r['setting_discharge_ocp_trip'],205)
        self.assertEqual(r['setting_charge_otp_trip'],55)
    def test_invalid_payload(self):
        self.assertIsNone(payload(b'\x00\x04\x04\x00\x00',2))
    def test_no_register(self):
        self.assertEqual(decode(b'',0x2000,EIA,0x2014),{})
