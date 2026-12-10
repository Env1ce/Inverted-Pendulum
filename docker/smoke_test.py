"""Check the shipped genome and native extension without a display."""
import json
import math
import pickle
from pathlib import Path

import numpy as np
from rust_module import Simulation

root = Path(__file__).resolve().parent.parent
with (root / "saves" / "lastgen.lg").open("rb") as f:
    name = pickle.load(f)
with (root / "saves" / (name + ".gen")).open("rb") as f:
    genome = pickle.load(f)

weights, bias = genome["weights"], genome["bias"]
assert [len(layer) for layer in weights] == [4, 3, 1]
assert [len(layer) for layer in bias] == [4, 3, 1]
assert all(len(neuron) == n for layer, n in zip(weights, [5, 4, 3]) for neuron in layer)
sim = Simulation()
sim.create_simulation(8, weights, bias, 180.0)
buf = np.zeros((8, 3), dtype=np.float64)
for _ in range(120):
    sim.step(buf)
assert np.isfinite(buf).all()
stats = json.loads(sim.get_generation_stats(1))
assert math.isfinite(stats["best_score"])
assert len(sim.reset_simulation()[0]) == 3
print("Native simulation smoke test passed")
