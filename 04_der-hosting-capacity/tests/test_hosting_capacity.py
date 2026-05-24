import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from hosting_capacity import evaluate,pv_command,storage_command,ev_command,hosting_sweep

class HostingCapacityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base=evaluate()
    def test_reference_feeder_converges_and_downstream_voltage_is_in_band(self):
        self.assertTrue(cls_bool(self.base["converged"]))
        self.assertGreaterEqual(self.base["downstream_min_pu"],0.95)
        self.assertLessEqual(self.base["downstream_max_pu"],1.05)
    def test_500kw_pv_raises_bus_675_voltage(self):
        r=evaluate([pv_command(500)])
        self.assertGreater(r["downstream_max_pu"],self.base["downstream_max_pu"])
    def test_storage_charge_and_discharge_have_opposite_source_power_effects(self):
        c=evaluate([storage_command(500,True)])
        d=evaluate([storage_command(500,False)])
        # Circuit.TotalPower is negative for source delivery in this reference case.
        self.assertLess(c["total_power_kw_kvar"][0],self.base["total_power_kw_kvar"][0])
        self.assertGreater(d["total_power_kw_kvar"][0],self.base["total_power_kw_kvar"][0])
    def test_ev_load_increases_source_delivery(self):
        r=evaluate([ev_command(500)])
        self.assertLess(r["total_power_kw_kvar"][0],self.base["total_power_kw_kvar"][0])
    def test_unity_pf_hosting_threshold_reproduces(self):
        r=hosting_sweep(step_kw=50,max_kw=1600,pf=1.0)
        self.assertEqual(r["hosting_capacity_kw"],1500)
        self.assertEqual(r["first_failing_case"]["pv_kw"],1550)
        self.assertFalse(r["first_failing_case"]["voltage_pass"])
    def test_absorbing_vars_increase_hosting(self):
        unity=hosting_sweep(step_kw=50,max_kw=1600,pf=1.0)
        q=hosting_sweep(step_kw=50,max_kw=3200,pf=-0.95)
        self.assertGreater(q["hosting_capacity_kw"],unity["hosting_capacity_kw"])
        self.assertEqual(q["hosting_capacity_kw"],3100)
        self.assertFalse(q["first_failing_case"]["thermal_pass"])

def cls_bool(x): return bool(x)

if __name__=="__main__": unittest.main(verbosity=2)
