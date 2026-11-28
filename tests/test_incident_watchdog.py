import importlib.util
import sqlite3
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("incident_watchdog",ROOT/"monitoring"/"incident_watchdog.py")
mod=importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

class IncidentMonitorTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        mod.init_db(self.db)
    def tearDown(self):self.db.close()
    def test_requires_two_failures_then_one_ticket(self):
        r=lambda ok:mod.process_measurement(self.db,"InnerOS","AMD-Qwen","P0",{"ok":ok,"status":200 if ok else None,"reason":"TEST"},email_recipient="ops@innerchispa.us")
        self.assertIsNone(r(False)["transition"])
        self.assertEqual("open",r(False)["transition"])
        self.assertIsNone(r(False)["transition"])
        self.assertEqual(3,self.db.execute("SELECT count(*) FROM outbox").fetchone()[0])
        self.assertIsNone(r(True)["transition"])
        self.assertEqual("resolved",r(True)["transition"])
        self.assertEqual(6,self.db.execute("SELECT count(*) FROM outbox").fetchone()[0])
        self.assertIsNone(r(True)["transition"])
    def test_distinct_site_tickets(self):
        a=mod.incident_id("Bellini","NVR")
        b=mod.incident_id("Casa","NVR")
        self.assertNotEqual(a,b)
    def test_no_healthy_fabrication(self):
        self.assertFalse(mod.probe("")["ok"])
        self.assertFalse(mod.probe("file:///etc/passwd")["ok"])
    def test_outbox_unconfigured_is_not_false_delivery(self):
        mod.process_measurement(self.db,"InnerOS","AMD-Qwen","P0",{"ok":False,"status":None,"reason":"timeout"},1,2)
        mod.flush_outbox(self.db)
        self.assertEqual(0,self.db.execute("SELECT count(*) FROM outbox WHERE delivered_at IS NOT NULL").fetchone()[0])

if __name__=="__main__":unittest.main()
