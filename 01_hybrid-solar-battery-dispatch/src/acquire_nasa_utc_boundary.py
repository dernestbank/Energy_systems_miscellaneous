from pathlib import Path
from urllib.request import urlopen, Request
import hashlib, csv
ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/'data'/'raw'
url=(
 'https://power.larc.nasa.gov/api/temporal/hourly/point'
 '?parameters=ALLSKY_SFC_SW_DWN'
 '&community=RE'
 '&longitude=-73.75'
 '&latitude=42.65'
 '&start=20250101'
 '&end=20260101'
 '&format=CSV'
 '&time-standard=UTC'
)
with urlopen(Request(url,headers={'User-Agent':'Mozilla/5.0 energy-systems-research'}),timeout=180) as r:
    data=r.read()
p=RAW/'nasa_power_albany_2025_plus_boundary_utc.csv'; p.write_bytes(data)
print('bytes',len(data),'sha256',hashlib.sha256(data).hexdigest(),p)
