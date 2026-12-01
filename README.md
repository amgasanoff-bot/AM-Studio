# AM-Studio (v0.6.1)

**English** | **[Русский](README.ru.md)**

**AM-Studio** is a lightweight, native cross-platform desktop GUI (**Windows 10–11**, **Linux**, and **macOS Apple Silicon**) for local AI image generation and old photo restoration powered by **Vulkan / Apple Metal** — with zero PyTorch/CUDA bloat or manual C++ compilation required.

Pre-built releases bundle the `stable-diffusion.cpp` (`sd-cli`) binary with full GPU acceleration for **AMD Radeon, NVIDIA, Intel GPUs, and Apple M1–M5**, plus GGUF quantized models (`Fibo 2.0`, `FLUX.2 Klein 4B/9B`, `FLUX.1`, `SD3`, `SDXL`).

![AM-Studio Screenshot](screenshot.png)

### Key Features

- **Text-to-Image & Image-to-Image Editing / Restoration:** Ready-to-use presets for restoring and colorizing vintage family photos, removing scratches/creases, upscaling, and creative generation.
- **Interactive Before / After Split Slider (`◫`):** Drag the split handle directly over the preview canvas to compare original and restored/edited photos in real time.
- **Native 2x / 4x AI Upscaler (`🔍 Upscale`):** Tiled ESRGAN upscaling (`Sber Real-ESRGAN x4`, `Real-ESRGAN x4+`, `4x-UltraSharp`) running natively on Vulkan / Metal with instant **Before / After** split comparison.
- **Built-in Model Manager:** One-click download of GGUF models, ESRGAN upscalers, VAE, text encoders (`CLIP`, `T5`, `Qwen3`), and VRAM recommendations.
- **Seed Control (`🎲` / `📌`) & One-Click Re-Edit:** Lock your favorite seed or send any generated output from the gallery straight back into Edit mode.
- **Dark & Light Themes (`🌙` / `☀️`) + Custom Storage Path:** Switch themes on the fly, store heavy models on any drive, and check for GitHub updates directly from Settings (`⚙`).
- **Large Photo Stability:** Built-in `--vae-tiling` and automatic downscaling of oversized edit inputs (`>1536 px`) prevent VRAM timeouts (`ErrorDeviceLost`).

### Installation

Download the latest release for your OS from the **[Releases](https://github.com/amgasanoff-bot/AM-Studio/releases/latest)** page:

- **Windows (10–11):** Run `AM-Studio-v0.6.1-Setup.exe` (installer) or extract `AM-Studio-v0.6.1-win64-vulkan.zip` (portable).
- **Linux (Ubuntu / Debian / Mint):**
  ```bash
  sudo apt install ./am-studio_0.6.1_amd64.deb
  ```
- **Linux (Fedora / Alt Linux / openSUSE / RED OS):**
  ```bash
  sudo dnf install ./am-studio-0.6.1-1.x86_64.rpm
  ```
- **macOS (Apple Silicon M1–M5, Metal):** Extract `AM-Studio-v0.6.1-macos-arm64-metal.zip` and launch `AM-Studio.app`.

### License

MIT License
