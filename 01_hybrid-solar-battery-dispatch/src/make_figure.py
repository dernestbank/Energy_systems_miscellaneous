from pathlib import Path
import matplotlib.pyplot as plt
from optimize_dispatch import optimize
r=optimize(); rows=r['rows']; h=[x[0] for x in rows]
fig,ax=plt.subplots(figsize=(10,5))
ax.plot(h,[x[2] for x in rows],label='Synthetic solar MW')
ax.plot(h,[x[6] for x in rows],label='Export MW')
ax.plot(h,[x[5] for x in rows],label='Battery SOC MWh')
ax.step(h,[x[3]-x[4] for x in rows],where='mid',label='Net battery charge MW')
ax.set(xlabel='Hour',ylabel='MW / MWh',title='Synthetic Solar + Battery Optimized Dispatch')
ax.grid(True,alpha=.25); ax.legend(ncol=2); fig.tight_layout()
out=Path(__file__).parents[1]/'artifacts'/'optimized_dispatch.png'; out.parent.mkdir(exist_ok=True)
fig.savefig(out,dpi=180)
print(out)
