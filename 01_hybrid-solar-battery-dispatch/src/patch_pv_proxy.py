from pathlib import Path
p=Path(__file__).with_name('public_month_study.py')
s=p.read_text(encoding='utf-8')
s=s.replace("    pv_dc_mw: float = 8.0\n    pv_ac_limit_mw: float = 5.0\n    performance_ratio: float = 0.85", "    pv_dc_mw: float = 7.5\n    pv_ac_limit_mw: float = 5.0\n    system_loss_fraction: float = 0.14\n    inverter_efficiency: float = 0.96")
s=s.replace("    raw = plant.pv_dc_mw * (arr / 1000.0) * plant.performance_ratio\n    return np.minimum(raw, plant.pv_ac_limit_mw)", "    if not 0 <= plant.system_loss_fraction < 1 or not 0 < plant.inverter_efficiency <= 1:\n        raise ValueError('invalid PV loss/efficiency assumptions')\n    raw = plant.pv_dc_mw * (arr / 1000.0) * (1-plant.system_loss_fraction) * plant.inverter_efficiency\n    return np.minimum(raw, plant.pv_ac_limit_mw)")
p.write_text(s,encoding='utf-8')
print('patched PV proxy',p)
