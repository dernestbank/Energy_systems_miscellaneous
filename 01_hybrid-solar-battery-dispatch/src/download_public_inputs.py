from pathlib import Path
from urllib.request import urlopen, Request
import hashlib

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'data' / 'raw'
RAW.mkdir(parents=True, exist_ok=True)

url = (
    'https://power.larc.nasa.gov/api/temporal/hourly/point'
    '?parameters=ALLSKY_SFC_SW_DWN'
    '&community=RE'
    '&longitude=-73.75'
    '&latitude=42.65'
    '&start=20260829'
    '&end=20260829'
    '&format=CSV'
    '&time-standard=LST'
)
out = RAW / 'nasa_power_albany_20260829.csv'
req = Request(url, headers={'User-Agent':'Mozilla/5.0 portfolio-research'})
with urlopen(req, timeout=90) as r:
    data = r.read()
out.write_bytes(data)
print(out)
print('bytes', len(data))
print('sha256', hashlib.sha256(data).hexdigest())
