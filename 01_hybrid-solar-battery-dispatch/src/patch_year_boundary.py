from pathlib import Path
p=Path(__file__).with_name('public_year_study.py')
s=p.read_text(encoding='utf-8')
s=s.replace("RAW/'nasa_power_albany_2025_utc.csv'","RAW/'nasa_power_albany_2025_plus_boundary_utc.csv'")
s=s.replace("if len(out)!=8760:\n        raise ValueError(f'Expected 8760 NASA hourly values, got {len(out)}')","if len(out)!=8784:\n        raise ValueError(f'Expected 8784 NASA hourly values including Jan-1 UTC boundary, got {len(out)}')")
p.write_text(s,encoding='utf-8')
print('patched',p)
