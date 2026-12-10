# Inverted Pendulum — Docker demonstration

Based on the original `test/nn-vova` commit `de85e7c`.
The Rust physics, neural network, scoring and evolution code are unchanged.
The packaged seed is the repository's generation 1360, with a 5-4-3-1 network.
The simulation starts automatically with the original population of 10,000.
The seed is not a guarantee that every agent will balance.

## Run from a release (Linux containers, x86-64)

Install Docker Desktop (Windows/macOS) or Docker Engine (Linux). Docker Desktop
must be in Linux-container mode. Download the image archive from the release,
then run in its download directory:

```sh
docker load -i inverted-pendulum-demo-linux-amd64.tar.gz
docker run --rm --init -p 127.0.0.1:6080:6080 inverted-pendulum-demo:0.1.0
```

Open http://localhost:6080/vnc.html?autoconnect=1&resize=scale in a browser.
Use the terminal inside the browser for commands such as `pause`, `continue`,
`set --renderrange 0 100`, `savegen`, `show --statistics` and `quit`.
Stop the container with Ctrl+C in the host terminal.

## Build from source

Download/extract the release source, or clone this branch, then run in the
project directory:

```sh
docker compose up --build
```

Open the same browser address. No host Python, Rust, OpenGL or X server is needed.
The browser desktop has no authentication; keep the published port bound to
127.0.0.1, not a public network.

The container's new saves and statistics are temporary when it is removed.
This demo deliberately does not overwrite existing host saves. For a persistent
container use a named container without --rm and restart it with docker start.
The x86-64 release image may be slower under emulation on ARM hosts.

## Verification

The Docker build runs a native Rust/Python smoke test with the packaged genome.
The release workflow additionally checks the browser endpoint and simulation
window before publishing the image archive. Windows-specific console calls are
skipped on Linux and the console uses a thread there so terminal input works.
