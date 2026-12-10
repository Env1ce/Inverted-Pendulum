"""Portable presentation front end; the original Rust simulation is unchanged."""
import argparse
import io
import json
import math
import pickle
import sys
import queue
import threading
import random
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox

import numpy as np
import pygame
from rust_module import Simulation

ROOT = Path(__file__).resolve().parent
SEED = ROOT / "saves" / "gen_1360.gen"
APP_DIR = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else ROOT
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
        self.paused = True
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

HELP = """Commands:
  start_simulation / continue   resume simulation
  pause                         pause
  loadgen [number | path]       select .gen/.json (no argument: file dialog)
  listgen                       list available saves
  savegen [path]                save best controller (no argument: file dialog)
  nextgen                       select best and create next generation
  restart                       restart current controller
  set --population N            recreate population (1..10000)
  set --renderrange A B         display agents [A:B]
  show --best / show --all      focus best agent / restore range
  show --statistics             print current fitness and balance
  get --fps                     print FPS
  fast                          toggle speed
  brandnewsim                   start with random weights
  help / quit
Paths with spaces may be quoted. The gold agent uses the seed without mutation.
"""

def save_dirs():
    return list(dict.fromkeys([APP_DIR / "saves", Path.cwd() / "saves", APP_DIR, Path.cwd(), ROOT / "saves"]))

def available():
    found = {}
    for folder in save_dirs():
        for path in folder.glob("gen_*.gen"):
            suffix = path.stem.removeprefix("gen_")
            if suffix.isdecimal():
                found.setdefault(int(suffix), path)
    return found

def locate(value):
    value = value.strip().strip('"').strip("'")
    if value.isdecimal():
        gen = int(value)
        path = available().get(gen)
        if path is None:
            raise FileNotFoundError(f"gen_{gen}.gen not found; use loadgen with its full path")
        return path
    return Path(value).expanduser()

def startup_seed(value):
    if value:
        return locate(value)
    # Honor the user's existing lastgen pointer, if the EXE is placed next
    # to the local saves folder. Do not silently select an unrelated file.
    for folder in dict.fromkeys([APP_DIR / "saves", Path.cwd() / "saves"]):
        pointer = folder / "lastgen.lg"
        if pointer.is_file():
            try:
                raw = pointer.read_bytes()
                if len(raw) > 1024:
                    continue
                name = DataOnlyUnpickler(io.BytesIO(raw)).load()
                if isinstance(name, str) and name.startswith("gen_") and name[4:].isdecimal():
                    candidate = folder / (name + ".gen")
                    read_gen(candidate)
                    return candidate
            except Exception as exc:
                print(f"Local lastgen ignored: {exc}", flush=True)
    return SEED

def save_best(demo, path):
    w, b = demo.sim.find_best_unit()
    obj = {"gen": demo.genome["gen"], "weights": w, "bias": b}
    if path.suffix.lower() == ".json":
        path.write_text(json.dumps(obj, allow_nan=False), encoding="utf-8")
    else:
        path.write_bytes(pickle.dumps(obj, protocol=4))

def random_gen():
    w = [[[random.uniform(-3,3) for _ in range(n)] for _ in range(m)] for n,m in zip(ARCH,ARCH[1:])]
    b = [[random.uniform(-1,1) for _ in range(m)] for m in ARCH[1:]]
    return {"gen": 0, "weights": w, "bias": b}

def read_console(commands):
    while True:
        try:
            line = input(">>> ")
        except (EOFError, OSError):
            return
        commands.put(line)

def run(args):
    seed = startup_seed(args.generation)
    demo = Demo(args.population, read_gen(seed))
    commands = queue.Queue()
    pygame.init()
    try:
        screen = pygame.display.set_mode((1100, 720), pygame.RESIZABLE)
        pygame.display.set_caption("Inverted Pendulum | Presentation")
        font = pygame.font.SysFont("Arial", 22)
        small = pygame.font.SysFont("Arial", 17)
        clock = pygame.time.Clock()
        status = f"Loaded generation {demo.genome['gen']} from {seed.name}"
        print("Inverted Pendulum presentation console", flush=True)
        print(status, flush=True)
        print("Type start_simulation or press Space. Type help for commands.", flush=True)
        if seed == SEED:
            print("Bundled fallback, not the missing trained local generation. Use loadgen to select your own save.", flush=True)
        threading.Thread(target=read_console, args=(commands,), daemon=True).start()
        running = True
        render_range = (0, min(100,demo.count))
        focus_best = False
        best_index = 0
        fps_counter = 0
        def command(line):
            nonlocal running, render_range, focus_best, status
            cmd, _, arg = line.strip().partition(" ")
            cmd, arg = cmd.lower(), arg.strip()
            if not cmd:
                return
            if cmd in ("start_simulation","continue","resume"):
                demo.paused = False
                status = "Running"
            elif cmd == "pause":
                demo.paused = True
                status = "Paused"
            elif cmd in ("quit","exit"):
                running = False
                return
            elif cmd == "help":
                print(HELP, flush=True)
                return
            elif cmd == "loadgen":
                path = locate(arg) if arg else dialog("askopenfilename", title="Load generation", initialdir=str(APP_DIR), filetypes=[("Generation", "*.gen *.json"), ("All files", "*.*")])
                if not path:
                    return
                path = Path(path)
                demo.install(read_gen(path))
                status = f"Loaded generation {demo.genome['gen']}: {path.name}"
            elif cmd == "listgen":
                for gen,path in sorted(available().items()):
                    print(f"{gen}: {path}", flush=True)
                return
            elif cmd == "savegen":
                path = locate(arg) if arg else dialog("asksaveasfilename", title="Save best controller", initialdir=str(APP_DIR), defaultextension=".gen", initialfile=f"gen_{demo.genome['gen']}.gen", filetypes=[("Generation","*.gen"),("JSON","*.json")])
                if not path:
                    return
                path = Path(path)
                if arg and path.exists():
                    raise FileExistsError("Choose a new filename or use S to confirm overwrite")
                save_best(demo, path)
                status = f"Saved {path.name}"
            elif cmd == "nextgen":
                demo.advance()
                status = f"New generation {demo.genome['gen']}"
            elif cmd == "restart":
                demo.install(demo.genome)
                status = "Generation restarted"
            elif cmd == "brandnewsim":
                demo.install(random_gen())
                status = "Random generation created"
            elif cmd == "fast":
                demo.fast = not demo.fast
                status = "Fast mode " + ("ON" if demo.fast else "OFF")
            elif cmd == "set":
                flags = arg.split()
                if len(flags) == 2 and flags[0] == "--population":
                    count = int(flags[1])
                    if not 1 <= count <= 10000:
                        raise ValueError("Population must be 1..10000")
                    previous = demo.count
                    demo.count = count
                    try:
                        demo.install(demo.genome)
                    except Exception:
                        demo.count = previous
                        raise
                    render_range = (0,min(100,count))
                    status = f"Population set to {count}"
                elif len(flags) == 3 and flags[0] == "--renderrange":
                    a,b = map(int, flags[1:])
                    if not 0 <= a < b <= demo.count:
                        raise ValueError("Expected 0 <= A < B <= population")
                    render_range = (a,b)
                    focus_best = False
                    status = f"Render range {a}:{b}"
                else:
                    raise ValueError("Use set --population N or set --renderrange A B")
            elif cmd == "show" and arg == "--best":
                focus_best = True
                status = "Showing current highest-fitness agent"
            elif cmd == "show" and arg == "--all":
                focus_best = False
                status = "Showing selected render range"
            elif cmd == "show" and arg == "--statistics":
                st = json.loads(demo.sim.get_generation_stats(demo.genome["gen"]))
                print(json.dumps(st,indent=2), flush=True)
                print(f"Longest balance: {st['max_balance_steps']*0.0083333:.2f} simulated seconds", flush=True)
                return
            elif cmd in ("get","show") and arg == "--fps":
                print(f"{clock.get_fps():.1f} FPS", flush=True)
                return
            else:
                raise ValueError("Unknown command; type help")
            print(status, flush=True)
        def safe_command(line):
            nonlocal status
            try:
                command(line)
            except Exception as exc:
                status = f"Error: {exc}"
                print(status, flush=True)
        keys = {pygame.K_ESCAPE:"quit",pygame.K_f:"fast",pygame.K_r:"restart",pygame.K_n:"nextgen",pygame.K_l:"loadgen",pygame.K_s:"savegen",pygame.K_b:"show --best",pygame.K_a:"show --all"}
        while running:
            for _ in range(32):
                try:
                    line = commands.get_nowait()
                except queue.Empty:
                    break
                safe_command(line)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_SPACE:
                        safe_command("continue" if demo.paused else "pause")
                    elif event.key in keys:
                        safe_command(keys[event.key])
            if not running:
                break
            if not demo.paused:
                for _ in range(12 if demo.fast else 2):
                    demo.step()
            fps_counter += 1
            if fps_counter % 12 == 1 or best_index >= demo.count:
                st = json.loads(demo.sim.get_generation_stats(demo.genome["gen"]))
                best_index = st["best_unit_index"]
            screen.fill((10,14,23))
            width,height = screen.get_size()
            scale = min(width/1700,max(1,height-125)/900)
            xoff,yoff = (width-1700*scale)/2,112
            def xy(x,y):
                return (round(xoff+x*scale),round(yoff+y*scale))
            pygame.draw.line(screen,(65,79,100),xy(0,800),xy(1700,800),2)
            # Include the highest-fitness agent even when its index is outside
            # the first 100. Highlight it separately from the unmutated seed.
            indices = [best_index] if focus_best else list(dict.fromkeys([*range(*render_range),best_index]))
            for index in indices:
                x,px,py = demo.buf[index]
                if not all(math.isfinite(float(v)) and abs(v)<1e6 for v in (x,px,py)):
                    continue
                color = (96,165,250) if index else (255,193,84)
                if index == best_index and index != 0:
                    color = (255,117,190)
                pygame.draw.rect(screen,color,(*xy(x,700),max(1,round(200*scale)),max(1,round(100*scale))),max(1,round(2*scale)))
                pygame.draw.line(screen,color if index in (0,best_index) else (59,190,120),xy(x+100,700),xy(px,py),max(1,round(3*scale)))
                pygame.draw.circle(screen,color,xy(px,py),max(2,round(8*scale)))
            lines = [
                (font,f"Generation {demo.genome['gen']} | Agents {demo.count:,} | Step {demo.steps:,}/{LIMIT} | {'PAUSED' if demo.paused else 'RUNNING'}"),
                (small,"L Load   S Save   Space Pause   R Restart   N Next   F Fast   B Best   A All   Esc Exit"),
                (small,status[:115]),
                (small,f"Best agent #{best_index} | Gold: seed | Pink: best mutant | {'Best only' if focus_best else 'Range '+str(render_range)}"),
            ]
            for i,(face,line) in enumerate(lines):
                screen.blit(face.render(line,True,(224,232,244)),(14,8+25*i))
            pygame.display.flip()
            clock.tick(60)
    finally:
        pygame.quit()

def benchmark(path):
    # Test the unchanged seed alone, without random mutations.
    rows = []
    for file in sorted((ROOT / "saves").glob("gen_*.gen")):
        try:
            genome = read_gen(file)
        except (ValueError, TypeError, KeyError, pickle.UnpicklingError):
            continue
        sim = Simulation()
        sim.create_simulation(1,genome["weights"],genome["bias"],180.0)
        buf = np.zeros((1,3),dtype=np.float64)
        for _ in range(LIMIT):
            sim.step(buf)
        st = json.loads(sim.get_generation_stats(genome["gen"]))
        rows.append({"file":file.name,"generation":genome["gen"],"max_balance_steps":st["max_balance_steps"],"seconds":round(st["max_balance_steps"]*0.0083333,3),"total_balance_steps":st["total_balance_steps"],"score":st["best_score"]})
    rows.sort(key=lambda row: row["max_balance_steps"],reverse=True)
    Path(path).write_text(json.dumps(rows,indent=2),encoding="utf-8")
    print(json.dumps(rows[:12],indent=2))
    assert rows, "No compatible saves"

def self_test():
    import tempfile
    genome = read_gen(SEED)
    demo = Demo(8,genome)
    for _ in range(120):
        demo.step()
    assert np.isfinite(demo.buf).all()
    assert len(demo.sim.find_best_unit()[0]) == 3
    demo.advance()
    assert demo.genome["gen"] == genome["gen"]+1
    demo.install(read_gen(SEED))
    assert demo.genome["gen"] == genome["gen"]
    assert locate(str(genome["gen"])).is_file()
    with tempfile.TemporaryDirectory() as tmp:
        for ext in (".gen",".json"):
            target=Path(tmp)/("test"+ext)
            save_best(demo,target)
            demo.install(read_gen(target))
    pygame.init()
    pygame.display.set_mode((320,200))
    pygame.display.flip()
    pygame.quit()
    print("Native and save/load smoke test passed",flush=True)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--generation")
    parser.add_argument("--population",type=int,default=10000)
    parser.add_argument("--self-test",action="store_true")
    parser.add_argument("--benchmark",type=Path)
    args=parser.parse_args()
    if args.self_test:
        self_test()
    elif args.benchmark:
        benchmark(args.benchmark)
    else:
        if not 1<=args.population<=10000:
            parser.error("population must be 1..10000")
        try:
            run(args)
        except Exception as exc:
            print(f"Fatal: {exc}",flush=True)
            root=tk.Tk()
            root.withdraw()
            messagebox.showerror("Inverted Pendulum",str(exc),parent=root)
            root.destroy()
            raise

if __name__=="__main__":
    main()
