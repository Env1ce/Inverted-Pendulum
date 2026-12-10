FROM rust:bookworm AS rust-toolchain
FROM python:3.13-slim-bookworm AS builder
ENV CARGO_HOME=/usr/local/cargo RUSTUP_HOME=/usr/local/rustup
ENV PATH=/usr/local/cargo/bin:$PATH
COPY --from=rust-toolchain /usr/local/cargo /usr/local/cargo
COPY --from=rust-toolchain /usr/local/rustup /usr/local/rustup
RUN apt-get update && apt-get install -y --no-install-recommends build-essential pkg-config && rm -rf /var/lib/apt/lists/*
RUN python -m pip install --no-cache-dir maturin
WORKDIR /build
COPY rust_test/Cargo.toml rust_test/Cargo.lock ./
COPY rust_test/src ./src
RUN maturin build --release --locked --compatibility linux --interpreter python --out /wheels

FROM python:3.13-slim-bookworm
ENV PYTHONUNBUFFERED=1 PYGAME_HIDE_SUPPORT_PROMPT=1 SDL_AUDIODRIVER=dummy LIBGL_ALWAYS_SOFTWARE=1 DISPLAY=:99 PENDULUM_AUTOSTART=1 MPLBACKEND=QtAgg
RUN apt-get update && apt-get install -y --no-install-recommends \
    xvfb x11vnc novnc websockify openbox xterm x11-utils wmctrl \
    libgl1 libgl1-mesa-dri libglu1-mesa libglfw3 libegl1 libasound2 \
    libxkbcommon-x11-0 libxcb-cursor0 libxcb-icccm4 libxcb-image0 \
    libxcb-keysyms1 libxcb-render-util0 libxcb-xinerama0 libxcb-xkb1 \
    libdbus-1-3 libfontconfig1 fonts-dejavu-core xfonts-base \
    && rm -rf /var/lib/apt/lists/*
COPY --from=builder /wheels /wheels
RUN python -m pip install --no-cache-dir numpy pygame-ce glfw PyOpenGL Pillow matplotlib PyQt6 /wheels/*.whl && rm -rf /wheels
RUN useradd -m -u 10001 pendulum
WORKDIR /app
COPY --chown=pendulum:pendulum main.py console_module.py gen_saver.py render_module.py training_logger.py training_analyzer.py ./
COPY --chown=pendulum:pendulum textures ./textures
COPY --chown=pendulum:pendulum hf ./hf
COPY --chown=pendulum:pendulum saves/lastgen.lg saves/gen_1360.gen ./saves/
COPY --chown=pendulum:pendulum docker/smoke_test.py docker/start.sh ./docker/
RUN chown -R pendulum:pendulum /app && chmod +x docker/start.sh
USER pendulum
RUN python docker/smoke_test.py
EXPOSE 6080
ENTRYPOINT ["/app/docker/start.sh"]
