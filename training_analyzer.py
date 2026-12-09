import csv
from matplotlib.widgets import Button

import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
import json
from pathlib import Path

path = Path(__file__).parent / "training_data.json"

STAGNATION_LIMIT = 10
last_data = None

plt.style.use("dark_background")

fig, (ax0, ax1, ax2) = plt.subplots(
    3, 1,
    figsize=(12, 10),
    gridspec_kw={"height_ratios": [1, 2, 2]}
)

fig.suptitle("NEAT Training Analyzer")


def validate_data(d):
    if not isinstance(d, list) or not d:
        return False

    required_keys = {
        "generation",
        "best_score",
        "average_score",
        "best_unit_index",
        "max_balance_steps",
        "total_balance_steps"
    }

    for generation in d:
        if not isinstance(generation, dict):
            return False

        if not required_keys.issubset(generation):
            return False

        for key in required_keys:
            if type(generation[key]) not in (int, float):
                return False

    return True

def analyze(d):
    best_score = d[0]["best_score"]
    last_improvement = d[0]["generation"]

    for generation in d:
        if generation["best_score"] > best_score:
            best_score = generation["best_score"]
            last_improvement = generation["generation"]

    current = d[-1]
    stagnation = current["generation"] - last_improvement

    return best_score, stagnation



def update(frame):
    global last_data

    try:
        with open(path, "r") as f:
            d = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return

    if not validate_data(d):
        print("Invalid training data")
        return

    if d == last_data:
        return

    last_data = d


    generations = []
    best_scores = []
    average_scores = []
    max_balance_steps = []
    total_balance_steps = []

    for generation in d:
        generations.append(generation["generation"])
        best_scores.append(generation["best_score"])
        average_scores.append(generation["average_score"])
        max_balance_steps.append(generation["max_balance_steps"])
        total_balance_steps.append(generation["total_balance_steps"])

    best_score, stagnation = analyze(d)
    current = d[-1]

    if stagnation >= STAGNATION_LIMIT:
        status = "WARNING: Stagnation"
        color = "red"
    else:
        status = "Normal"
        color = "limegreen"

    ax0.clear()
    ax1.clear()
    ax2.clear()

    # Statistics panel
    ax0.axis("off")

    statistics = (
        f"Generation: {current['generation']}\n"
        f"Best score: {best_score:.2f}\n"
        f"Average score: {current['average_score']:.2f}\n"
        f"Best unit: {current['best_unit_index']}"
    )

    balance = (
        f"Max balance: {current['max_balance_steps']}\n"
        f"Total balance: {current['total_balance_steps']}\n"
        f"Without improvement: {stagnation}"
    )

    ax0.text(
        0.02, 0.95, statistics,
        fontsize=12,
        va="top",
        transform=ax0.transAxes
    )

    ax0.text(
        0.55, 0.95, balance,
        fontsize=12,
        va="top",
        transform=ax0.transAxes
    )

    ax0.text(
        0.55, 0.10, status,
        fontsize=13,
        color=color,
        transform=ax0.transAxes
    )

    # Score graph
    ax1.plot(
        generations, best_scores,
        label="Best score",
        color="cyan"
    )

    ax1.plot(
        generations, average_scores,
        label="Average score",
        color="orange"
    )

    ax1.set_title("Neural network training")
    ax1.set_ylabel("Score")
    ax1.legend()
    ax1.grid(alpha=0.2)

    # Balance graph
    ax2.plot(
        generations, max_balance_steps,
        label="Max balance",
        color="limegreen"
    )

    ax2.plot(
        generations, total_balance_steps,
        label="Total balance",
        color="violet"
    )

    ax2.set_title("Pendulum balance statistics")
    ax2.set_xlabel("Generation")
    ax2.set_ylabel("Balance steps")
    ax2.legend()
    ax2.grid(alpha=0.2)



def export_csv(event):
    if not last_data:
        print("No data to export")
        return

    csv_path = path.parent / "training_results.csv"

    fields = [
        "generation",
        "best_score",
        "average_score",
        "best_unit_index",
        "max_balance_steps",
        "total_balance_steps"
    ]

    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f, fieldnames=fields, extrasaction="ignore"
        )
        writer.writeheader()
        writer.writerows(last_data)

    print("CSV saved:", csv_path)


def save_png(event):
    if not last_data:
        print("No data to save")
        return

    png_path = path.parent/ "stat_file_save" / "training_graphs.png"
    fig.savefig(png_path, dpi=200)
    print("PNG saved:", png_path)


plt.tight_layout(rect=[0, 0.10, 1, 0.96])

csv_ax = fig.add_axes([0.15, 0.02, 0.30, 0.05])
png_ax = fig.add_axes([0.55, 0.02, 0.30, 0.05])

csv_button = Button(
    csv_ax, "Export CSV",
    color="#333333",
    hovercolor="#555555"
)

png_button = Button(
    png_ax, "Save PNG",
    color="#333333",
    hovercolor="#555555"
)

csv_button.on_clicked(export_csv)
png_button.on_clicked(save_png)

animation = FuncAnimation(
    fig,
    update,
    interval=1000,
    cache_frame_data=False
)

plt.show()


