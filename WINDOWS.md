# Inverted Pendulum — Windows presentation

Download InvertedPendulum.exe from the Windows demo release and launch it on
64-bit Windows. Docker, Python and Rust installations are not required.
The EXE is unsigned. Windows may display a reputation warning.

The separate Pygame front end runs the original Rust simulation, physics,
neural network, mutation and scoring code. It starts with the bundled
generation 1360 and 10,000 agents, displaying the first 100. The first agent
uses the loaded controller without mutation; the rest are mutated copies.

- L: load a compatible .gen or .json file from any directory (5-4-3-1).
- S: save the current best controller to a chosen file.
- Space: pause/resume.
- R: restart from the loaded seed.
- N: select the best controller and start the next generation.
- F: toggle faster simulation.
- Esc: exit.

Automatic evolution occurs after 18,001 steps. No automatic files are written;
your original saves are not changed unless you explicitly choose to overwrite.
Old incompatible flat-weight saves are rejected. Pickle loading rejects globals
and accepts only generation data; use your own trusted files.

For a slower computer, launch from PowerShell:
```powershell
.\InvertedPendulum.exe --population 1000
```

The CI build tests the original Rust extension, generation loading, evolution,
and the packaged EXE with SDL's dummy video driver. This is not a test on
your specific graphics hardware.
