import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'smart_seplos_bms'))
from recovery import Recovery, scan_due

class RecoveryTests(unittest.TestCase):
    def test_disabled(self):
        r=Recovery(); r.scan(False,0); r.scan(False,30)
        self.assertFalse(r.recover(180,False,180))
    def test_two_scans(self):
        r=Recovery(); r.scan(False,0)
        self.assertFalse(r.recover(200,True,180))
        r.scan(False,30)
        self.assertTrue(r.recover(180,True,180))
        self.assertFalse(r.recover(179,True,180))
    def test_healthy(self):
        r=Recovery(); r.scan(False,0); r.scan(False,30); r.success(150)
        self.assertFalse(r.recover(200,True,180))
        r.scan(True,200); self.assertFalse(r.recover(400,True,180))
    def test_cooldown(self):
        r=Recovery(); r.scan(False,0); r.scan(False,30); r.last_cleanup=180
        self.assertFalse(r.recover(3779,True,180))
        self.assertTrue(r.recover(3780,True,180))
    def test_retry(self):
        r=Recovery(failures=1,last_attempt=10)
        self.assertFalse(r.due(14)); self.assertTrue(r.due(15))
        r.failures=100; self.assertFalse(r.due(69)); self.assertTrue(r.due(70))
        r.success(70); self.assertTrue(r.due(71))
    def test_scan_pacing(self):
        self.assertTrue(scan_due(None,0,180,30,False))
        self.assertFalse(scan_due(0,30,180,30,False))
        self.assertTrue(scan_due(0,30,180,30,True))
    def test_independent(self):
        a,b=Recovery(),Recovery()
        a.scan(False,0); a.scan(False,30)
        b.scan(True,30); b.success(30)
        self.assertTrue(a.recover(180,True,180))
        self.assertFalse(b.recover(180,True,180))
