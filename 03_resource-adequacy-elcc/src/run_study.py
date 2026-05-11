import json,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).parent))
from reliability import synthetic_profiles,simulate_fleet,elcc_bisection_fleet
load,solar,wind=synthetic_profiles(8760,42)
# Synthetic diversified fleet: 10 x 100 MW + 3 x 150 MW = 1450 MW.
