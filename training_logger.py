
import json
from pathlib import Path

path = Path(__file__).parent / "training_data.json"

history = []


def save_generation(simulation, generation):
    raw_data = simulation.get_generation_stats(generation)

    stats = json.loads(raw_data)

    new_history = history + [stats]

    temp_path = path.with_suffix(".tmp")

    with open(temp_path, "w", encoding="utf-8") as f:
        json.dump(new_history, f, indent=4)

    temp_path.replace(path)

    history.append(stats)

    print(f"Generation {generation} saved")
