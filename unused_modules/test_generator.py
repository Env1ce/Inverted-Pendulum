
import json
import random
import time
from pathlib import Path

path = Path(__file__).parent / "training_data.json"

with open(path, "r") as f:
    data = json.load(f)

while True:
    previous = data[-1]

    generation = previous["generation"] + 1

    best_score = previous["best_score"]
    best_unit_index = 0
    max_balance_steps = previous["max_balance_steps"]

    # 30% chance of improvement
    if random.random() < 0.3:
        best_score += random.uniform(10, 200)
        best_unit_index = random.randint(1, 3999)
        max_balance_steps += random.randint(60, 300)

    average_score = min(
        best_score,
        max(0, previous["average_score"] + random.uniform(-20, 60))
    )

    total_balance_steps = max(
        max_balance_steps,
        previous["total_balance_steps"] + random.randint(0, 500)
    )

    new_generation = {
        "generation": generation,
        "best_score": round(best_score, 2),
        "average_score": round(average_score, 2),
        "best_unit_index": best_unit_index,
        "max_balance_steps": max_balance_steps,
        "total_balance_steps": total_balance_steps
    }

    data.append(new_generation)

    temp_path = path.with_suffix(".tmp")

    with open(temp_path, "w") as f:
        json.dump(data, f, indent=4)

    temp_path.replace(path)

    print(f"Generation {generation} generated")

    time.sleep(1)
