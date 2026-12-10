"""Portable presentation front end; the original Rust simulation is unchanged."""
import argparse
import io
import json
import math
import pickle
import sys
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox

import numpy as np
import pygame
from rust_module import Simulation

ROOT = Path(__file__).resolve().parent
SEED = ROOT / "saves" / "gen_1360.gen"
ARCH = (5, 4, 3, 1)
LIMIT = 18001

class DataOnlyUnpickler(pickle.Unpickler):
    def find_class(self, module, name):
        raise pickle.UnpicklingError("Only plain generation data is supported")

    def persistent_load(self, pid):
        raise pickle.UnpicklingError("Persistent references are not supported")

def read_gen(path):
    with Path(path).open("rb") as f:
        raw = f.read(2_000_001)
    if len(raw) > 2_000_000:
        raise ValueError("Generation file is too large")
    if Path(path).suffix.lower() == ".json":
        obj = json.loads(raw)
    else:
        obj = DataOnlyUnpickler(io.BytesIO(raw)).load()
    if not isinstance(obj, dict):
        raise ValueError("Expected a generation dictionary")
    gen = obj.get("gen", 0)
    if type(gen) is not int or not 0 <= gen < 2**63:
        raise ValueError("Invalid generation number")
    weights, bias = obj["weights"], obj["bias"]
    if len(weights) != 3 or len(bias) != 3:
        raise ValueError("Expected architecture 5-4-3-1")
    def number(x):
        if type(x) not in (float, int) or not math.isfinite(x):
            raise ValueError("Non-finite or non-numeric weight")
        return float(x)
    w, b = [], []
    for layer, offsets, n_in, n_out in zip(weights, bias, ARCH, ARCH[1:]):
        if len(layer) != n_out or len(offsets) != n_out:
            raise ValueError("Layer size does not match 5-4-3-1")
        if any(len(neuron) != n_in for neuron in layer):
            raise ValueError("Input size does not match 5-4-3-1")
        w.append([[number(v) for v in neuron] for neuron in layer])
        b.append([number(v) for v in offsets])
    return {"gen": gen, "weights": w, "bias": b}

class Demo:
    def __init__(self, count, genome):
        self.count = count
        self.paused = False
        self.fast = False
        self.last_stats = None
        self.install(genome)

    def install(self, genome):
        sim = Simulation()
        sim.create_simulation(self.count, genome["weights"], genome["bias"], 180.0)
        buf = np.zeros((self.count, 3), dtype=np.float64)
        sim.step(buf)
        if not np.isfinite(buf).all():
            raise ValueError("Simulation produced non-finite coordinates")
        self.sim, self.buf, self.genome = sim, buf, genome
        self.steps = 1
        self.last_stats = None

    def advance(self):
        stats = json.loads(self.sim.get_generation_stats(self.genome["gen"]))
        weights, bias = self.sim.find_best_unit()
        self.install({"gen": self.genome["gen"] + 1, "weights": weights, "bias": bias})
        self.last_stats = stats

    def step(self):
        self.sim.step(self.buf)
        self.steps += 1
        if self.steps >= LIMIT:
            self.advance()

def dialog(kind, **kwargs):
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    try:
        return getattr(filedialog, kind)(parent=root, **kwargs)
    finally:
        root.destroy()

def run(args):
    demo = Demo(args.population, read_gen(args.generation or SEED))
    pygame.init()
    try:
        screen = pygame.display.set_mode((1100, 720), pygame.RESIZABLE)
        pygame.display.set_caption("Inverted Pendulum | Windows Demo")
        font = pygame.font.SysFont("Arial", 22)
        small = pygame.font.SysFont("Arial", 17)
        clock = pygame.time.Clock()
        status = "Loaded generation " + str(demo.genome["gen"])
        running = True
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key == pygame.K_SPACE:
                        demo.paused = not demo.paused
                    elif event.key == pygame.K_f:
                        demo.fast = not demo.fast
                    elif event.key == pygame.K_r:
                        demo.install(demo.genome)
                        status = "Generation restarted"
                    elif event.key == pygame.K_n:
                        demo.advance()
                        status = "Best controller selected; next generation"
                    elif event.key == pygame.K_l:
                        try:
                            path = dialog("askopenfilename", title="Load generation", filetypes=[("Generation", "*.gen *.json"), ("All files", "*.*")])
                            if path:
                                demo.install(read_gen(path))
                                status = "Loaded " + Path(path).name
                        except Exception as exc:
                            status = "Load failed: " + str(exc)
                    elif event.key == pygame.K_s:
                        try:
                            path = dialog("asksaveasfilename", title="Save best controller", defaultextension=".gen", initialfile=f"gen_{demo.genome['gen']}.gen", filetypes=[("Generation", "*.gen"), ("JSON", "*.json")])
                            if path:
                                w, b = demo.sim.find_best_unit()
                                obj = {"gen": demo.genome["gen"], "weights": w, "bias": b}
                                if Path(path).suffix.lower() == ".json":
                                    Path(path).write_text(json.dumps(obj, allow_nan=False), encoding="utf-8")
                                else:
                                    Path(path).write_bytes(pickle.dumps(obj, protocol=4))
                                status = "Saved " + Path(path).name
                        except Exception as exc:
                            status = "Save failed: " + str(exc)
            if not running:
                break
            if not demo.paused:
                for _ in range(12 if demo.fast else 2):
                    demo.step()
            screen.fill((10, 14, 23))
            width, height = screen.get_size()
            scale = min(width / 1700, max(1, height - 125) / 900)
            xoff = (width - 1700 * scale) / 2
            yoff = 112
            def xy(x, y):
                return (round(xoff + x * scale), round(yoff + y * scale))
            pygame.draw.line(screen, (65, 79, 100), xy(0, 800), xy(1700, 800), 2)
            for index, (x, px, py) in enumerate(demo.buf[:100]):
                if not all(math.isfinite(float(v)) and abs(v) < 1e6 for v in (x, px, py)):
                    continue
                color = (96, 165, 250) if index else (255, 193, 84)
                pygame.draw.rect(screen, color, (*xy(x, 700), max(1, round(200*scale)), max(1, round(100*scale))), max(1, round(2*scale)))
                pygame.draw.line(screen, (59, 190, 120) if index else color, xy(x+100, 700), xy(px, py), max(1, round(3*scale)))
                pygame.draw.circle(screen, color, xy(px, py), max(2, round(8*scale)))
            lines = [
                (font, f"Generation {demo.genome['gen']}  |  Agents {demo.count:,}  |  Step {demo.steps:,}/{LIMIT}  |  {'PAUSED' if demo.paused else 'RUNNING'}"),
                (small, "L Load generation   S Save best   Space Pause   R Restart   N Next gen   F Fast   Esc Exit"),
                (small, status[:115]),
            ]
            if demo.last_stats:
                st = demo.last_stats
                lines.append((small, f"Previous best: {st['best_score']:.2f}   Balance: {st['max_balance_steps']} steps"))
            for i, (face, line) in enumerate(lines):
                screen.blit(face.render(line, True, (224, 232, 244)), (14, 8 + 25*i))
            pygame.display.flip()
            clock.tick(60)
    finally:
        pygame.quit()

def self_test():
    genome = read_gen(SEED)
    demo = Demo(8, genome)
    for _ in range(120):
        demo.step()
    assert np.isfinite(demo.buf).all()
    assert len(demo.sim.find_best_unit()[0]) == 3
    demo.advance()
    assert demo.genome["gen"] == genome["gen"] + 1
    demo.install(read_gen(SEED))
    assert demo.genome["gen"] == genome["gen"]
    pygame.init()
    pygame.display.set_mode((320, 200))
    pygame.display.flip()
    pygame.quit()

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--generation", type=Path)
    parser.add_argument("--population", type=int, default=10000)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        self_test()
    else:
        if not 1 <= args.population <= 10000:
            parser.error("population must be 1..10000")
        try:
            run(args)
        except Exception as exc:
            root = tk.Tk()
            root.withdraw()
            messagebox.showerror("Inverted Pendulum", str(exc), parent=root)
            root.destroy()
            raise

if __name__ == "__main__":
    main()
