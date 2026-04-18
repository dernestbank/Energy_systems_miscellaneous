from pathlib import Path
import subprocess,sys,time,platform
ROOT=Path(__file__).resolve().parents[1]
out=ROOT/'artifacts'/'pytest_public_year.txt'
cmd=[sys.executable,'-m','pytest',str(ROOT/'tests'/'test_public_year_study.py'),'-q']
t0=time.time(); p=subprocess.run(cmd,capture_output=True,text=True,timeout=180); dt=time.time()-t0
text=(f'command={cmd}\nexit_code={p.returncode}\nruntime_s={dt:.3f}\npython={platform.python_version()}\n'
      +p.stdout+'\nSTDERR\n'+p.stderr)
out.write_text(text,encoding='utf-8')
print(text)
raise SystemExit(p.returncode)
