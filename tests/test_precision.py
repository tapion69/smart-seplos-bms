import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'smart_seplos_bms'))
from precision import display_precision
from advanced import FIELDS

class PrecisionTests(unittest.TestCase):
    def test_cells(self):
        for key in [f'cell_{i:02}' for i in range(1,17)]+['cell_min','cell_max','reported_cell_max','reported_cell_min','setting_cell_ovp_trip','setting_cell_uvp_release','setting_balance_start_voltage','setting_balance_start_delta','setting_balance_stop_delta','setting_cell_diff_alarm']:
            with self.subTest(key=key):
                self.assertEqual(display_precision(key,'V'),3)
    def test_pack(self):
        for key in ['voltage','reported_pack_max_voltage','reported_pack_min_voltage','recommended_upper_voltage','recommended_lower_voltage','setting_pack_ovp_trip','setting_pack_uvp_release','setting_pcs_charge_voltage']:
            with self.subTest(key=key):
                self.assertEqual(display_precision(key,'V'),2)
    def test_all_advanced_voltage_fields(self):
        for key,(_,unit,_) in FIELDS.items():
            if unit=='V':
                expected=3 if key.startswith(('reported_cell_','setting_cell_','setting_balance_')) else 2
                with self.subTest(key=key):
                    self.assertEqual(display_precision(key,unit),expected)
    def test_other_units_unchanged(self):
        for key,unit in [('cell_delta','mV'),('cell_count',None),('reported_cell_max_id',None),('reported_cell_max_temperature','°C'),('setting_cell_ovp_delay','s'),('setting_balance_high_temp_prohibit','°C')]:
            self.assertIsNone(display_precision(key,unit))
        self.assertEqual(display_precision('current','A'),2)
