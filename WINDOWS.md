# Inverted Pendulum — Windows presentation with console

Run InvertedPendulum.exe on Windows x64. No Docker, Python or Rust installation needed.
The console and graphical window open together; type start_simulation or press Space.
The EXE is unsigned and may trigger a Windows reputation warning.

The Pygame front end uses the original Rust physics, scoring, mutation and network.
Default fallback is generation 1360. It is NOT confirmed to be the successful controller
seen on Dec 9 at 19:52. That later local save is not in the repository. The release
includes a balance-report.json from the native simulation testing available saved
controllers individually for 18001 steps, without random mutations.

To use the actual trained generation:
- Put the EXE beside your existing saves directory. It will honor a compatible lastgen.lg.
- Or press L, select your own gen_*.gen file from any location.
- Or use console command loadgen 1370 (example only), or loadgen with a full path.
- Or launch InvertedPendulum.exe --generation "C:\\path\\to\\gen_1370.gen".
- Use set --population 1 to replay the exact saved controller alone without mutation.

Commands: start_simulation, pause, continue, loadgen [number or path], listgen,
savegen [new path], restart, nextgen, set --population N, set --renderrange A B,
show --best, show --all, show --statistics, get --fps, fast, brandnewsim, help, quit.
Keys: L load, S save, Space pause, R restart, N next, F fast, B best, A all, Esc exit.
The best current agent is included in the display even outside the selected range.
Gold is the unchanged seed; pink is the current best mutant.
No files are saved automatically. Old incompatible flat-weight saves are rejected.
The original console commands for external analyzer and headless render are not included.
