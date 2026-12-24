# Local Ollama on Linux

Home and work share a [systemd user service](../.config/systemd/user/ollama.service).
The remote profile leaves it out. Keep the installation in user space.

## Setup

1. Check the [current GPU requirements](https://docs.ollama.com/gpu). On the
   AMD desktop, confirm `rocminfo` lists the GPU. On the NVIDIA laptop, check
   `nvidia-smi`. Resolve driver issues separately before installing Ollama.
2. Follow the [manual Linux installation](https://docs.ollama.com/linux) for
   the current release and architecture. Extract under `~/.local/opt/ollama`
   instead of `/usr`. On AMD, include the matching ROCm package. The service
   expects `~/.local/opt/ollama/bin/ollama`; point `~/.local/bin/ollama` there.
3. Preview and [install the matching desktop profile](../MACHINE_PLAN.md).
   Once the service is linked, run `systemctl --user daemon-reload` and
   `systemctl --user enable --now ollama`.

## Verify and troubleshoot

Run a local model, then check `ollama ps` while it is loaded. The `PROCESSOR`
column shows whether the model fits entirely on the GPU or uses CPU memory too.
See the [Ollama FAQ](https://docs.ollama.com/faq).

- **Service fails:** Check `systemctl --user is-active ollama`, the executable
  path above and whether another service owns `127.0.0.1:11434`. Confirm which
  installation to keep before stopping services or moving model data.
- **Unexpected CPU use:** Check the driver, GPU support and available VRAM.
  The shared unit requests a 32,768-token context. Try a smaller local model
  or context to distinguish memory pressure from a missing GPU backend.
- **Machine-specific changes:** Keep local overrides in
  `~/.config/systemd/user/ollama.service.d/`. Leave the shared unit GPU-neutral.
