from pathlib import Path
import json, time, hashlib
from datetime import datetime, timezone, timedelta
import requests
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/"data"/"raw"/"smard_2025"
RAW.mkdir(parents=True,exist_ok=True)

SERIES={
    "pv_actual":{"filter":4068,"region":"DE","label":"Photovoltaic actual generation","unit":"MWh_per_hour"},
    "pv_forecast":{"filter":125,"region":"DE","label":"Photovoltaic forecast generation","unit":"MWh_per_hour"},
    "day_ahead_price":{"filter":4169,"region":"DE-LU","label":"DE/LU day-ahead wholesale price","unit":"EUR_per_MWh"},
}
BASE="https://www.smard.de/app/chart_data"
START=pd.Timestamp("2025-01-01T00:00:00Z")
END=pd.Timestamp("2026-01-01T00:00:00Z")
headers={"User-Agent":"PortfolioResearch/1.0 (+public-data engineering study)"}

manifest={"retrieved_utc":datetime.now(timezone.utc).isoformat(),"source":"Bundesnetzagentur | SMARD.de","license":"CC BY 4.0","series":{}}
frames=[]

for key,s in SERIES.items():
    fid=s["filter"]; region=s["region"]
    index_url=f"{BASE}/{fid}/{region}/index_hour.json"
    idx=requests.get(index_url,headers=headers,timeout=30)
    idx.raise_for_status()
    index_json=idx.json()
    (RAW/f"{key}_index_hour.json").write_text(json.dumps(index_json,indent=2),encoding="utf-8")
    windows=[]
    all_rows=[]
    for ts in index_json["timestamps"]:
        wstart=pd.to_datetime(ts,unit="ms",utc=True)
        wend=wstart+pd.Timedelta(days=7)
        if wend <= START or wstart >= END:
            continue
        url=f"{BASE}/{fid}/{region}/{fid}_{region}_hour_{ts}.json"
        resp=requests.get(url,headers=headers,timeout=30)
        resp.raise_for_status()
        payload=resp.json()
        windows.append({"timestamp":ts,"url":url,"meta_data":payload.get("meta_data")})
        for pair in payload.get("series",[]):
            if pair is None or len(pair)<2:
                continue
            t,v=pair[0],pair[1]
            all_rows.append((int(t),v))
        time.sleep(0.03)
    # exact raw API series for the selected year, deduplicated by epoch timestamp
    d=pd.DataFrame(all_rows,columns=["timestamp_ms","value"]).drop_duplicates("timestamp_ms").sort_values("timestamp_ms")
    d["timestamp_utc"]=pd.to_datetime(d["timestamp_ms"],unit="ms",utc=True)
    d=d[(d["timestamp_utc"]>=START)&(d["timestamp_utc"]<END)].copy()
    raw_csv=RAW/f"{key}_2025_hourly.csv"
    d.to_csv(raw_csv,index=False)
    meta={"filter":fid,"region":region,"label":s["label"],"unit":s["unit"],"index_url":index_url,"windows":windows,
          "rows":len(d),"start":str(d["timestamp_utc"].min()),"end":str(d["timestamp_utc"].max())}
    (RAW/f"{key}_fetch_metadata.json").write_text(json.dumps(meta,indent=2),encoding="utf-8")
    sha=hashlib.sha256(raw_csv.read_bytes()).hexdigest()
    manifest["series"][key]={**{k:v for k,v in meta.items() if k!="windows"},"sha256":sha}
    z=d[["timestamp_ms","timestamp_utc","value"]].copy()
    z=z.rename(columns={"value":key})
    frames.append(z)
    print(key,len(d),d["timestamp_utc"].min(),d["timestamp_utc"].max(),d["value"].isna().sum())

merged=frames[0]
for f in frames[1:]:
    merged=merged.merge(f,on=["timestamp_ms","timestamp_utc"],how="outer")
merged=merged.sort_values("timestamp_ms")
merged.to_csv(ROOT/"data"/"smard_2025_hourly_merged.csv",index=False)
manifest["merged_rows"]=len(merged)
manifest["merged_missing"]={c:int(merged[c].isna().sum()) for c in SERIES}
(ROOT/"data"/"SMARD_2025_MANIFEST.json").write_text(json.dumps(manifest,indent=2),encoding="utf-8")
print("merged",len(merged),manifest["merged_missing"])
