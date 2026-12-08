**[English](README.md) | [Русский](README.ru.md)**

# AM-Studio (`v0.8.3`)

![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20Linux%20%7C%20macOS-blue)
![Backend](https://img.shields.io/badge/Backend-Vulkan%20%7C%20Apple%20Metal-orange)
![UI](https://img.shields.io/badge/UI-PyQt6-green)
![License](https://img.shields.io/badge/License-MIT-lightgrey)

**AM-Studio** is a lightweight native cross-platform desktop GUI (**Windows 10–11, Linux, macOS Apple Silicon**) for local AI image generation, photo editing, old family photo restoration, and 2x/4x upscaling — powered by **Vulkan** and **Apple Metal** with zero Python/PyTorch/CUDA bloat or manual C++ compilation required.

![AM-Studio Screenshot](screenshot.png)

---

## Key Features (`v0.8.3`)

* **Unified Studio Hub:**
  * Settings, Model Manager, Presets, and Help are integrated into a single streamlined workspace window.
* **Built-in Model Manager (1-Click Download):**
  * Download ready-to-use quantized GGUF builds right inside the app (`Fibo 2.0 Edit Turbo`, `FLUX.2 Klein 4B / 9B`, `FLUX.1`, `SD3`, `SDXL`) along with required encoders (`Qwen3`, `CLIP-L`, `T5-XXL`), `VAE` files, and ESRGAN upscalers (`Sber Real-ESRGAN x4`, `Real-ESRGAN x4+`, `4x-UltraSharp`).
  * Displays installed status (`● INSTALLED`), VRAM recommendations, custom model storage folder selection, and safe deletion.
* **Text-to-Image, Photo Restoration & Colorization:**
  * Supports both **Text to Image** and instruction-based **Photo Editing / Restoration** (`--ref-image`).
  * Built-in and custom presets (`presets.json`) for B&W photo restoration, scratch/dust removal, colorization, denoising, and retouching.
* **Interactive Before / After Slider (`◫`) & History:**
  * Compare the original photo and processed result in real time directly on the canvas, copy to clipboard (`Ctrl+C`), and restore full generation parameters from history (`history.json`).
* **Batch Folder Processing (`Batch…`):**
  * Process entire folders of images (including `TIFF`) with automatic aspect-ratio detection, live per-file progress, and optional automatic `2x` upscaling.
* **Native 2x / 4x AI Upscaler & OOM Protection:**
  * Tiled ESRGAN upscaling with `--vae-tiling` and automatic smart downscaling of oversized inputs to prevent VRAM exhaustion (`ErrorDeviceLost`).
* **Bilingual UI (`EN` / `RU`) & Themes:**
  * Instant `EN / RU` language toggle and 3 built-in themes (Dark, Neutral Graphite, Light).

---

## Quick Installation

Download the latest release for your OS from the **[Releases](../../releases)** page:

* **Windows 10 / 11 (`x64`):** Run **`AM-Studio-v0.8.3-Setup.exe`** or unpack the portable `.zip` archive.
* **Ubuntu / Debian / Linux Mint (`amd64`):**
  ```bash
  sudo apt install ./am-studio_0.8.3_amd64.deb
  ```
* **Fedora / ALT Linux / openSUSE / RED OS (`x86_64`):**
  ```bash
  sudo dnf install ./am-studio-0.8.3-1.x86_64.rpm
  ```
* **macOS (`Apple Silicon M1–M5`):** Unpack **`AM-Studio-v0.8.3-macos-arm64.zip`** and move `AM-Studio.app` to `Applications`.

---

## System Requirements

* **OS:** Windows 10/11 (x64), Ubuntu 22.04–26.04 / Debian 12+ / Fedora / ALT Linux, macOS 13+ (Apple Silicon)
* **GPU:** Any GPU / iGPU with **Vulkan** support (AMD Radeon, NVIDIA, Intel) or **Apple Metal** (M1–M5)
* **RAM / VRAM:** 8–16 GB minimum (16–32 GB recommended for `9B` and `Q8_0` models)
