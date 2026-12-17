**[English](README.md) | [Русский](README.ru.md)**

# AM-Studio (`v1.1.10`)

![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20Linux%20%7C%20macOS-blue)
![Backend](https://img.shields.io/badge/Backend-Vulkan%20%7C%20Metal-orange)
![UI](https://img.shields.io/badge/UI-PyQt6-green)
![License](https://img.shields.io/badge/License-MIT-lightgrey)

**AM-Studio** is a lightweight native cross-platform desktop GUI (**Windows 10–11, Linux, macOS Apple Silicon**) for local AI image generation, photo editing, old family photo restoration, and 2x/4x upscaling — powered by **Vulkan** and **Apple Metal** with zero Python/PyTorch/CUDA bloat or manual C++ compilation required.

![AM-Studio Screenshot](screenshot.png)

---

## Key Features (v1.1.10)
- **3-Mode Workspace (`Create` · `Edit` · `Upscale`):** Clean single-window layout that automatically hides irrelevant controls for text generation, photo editing, or standalone `2x` / `4x` upscaling.
- **Built-in Model Manager (1-Click Download):** Download ready-to-use quantized GGUF builds inside the app (**Fibo 2.0 Edit Turbo**, **FLUX.2 Klein 4B / 9B**, **FLUX.3 Klein 5.6B**, **MiniMax-H3-Image**, **Krea 2 Turbo**, **Iris-3B Turbo**, **Ideogram 4.6**, **Z-Image-Turbo**, **Qwen-Image Edit**) along with required encoders, VAE files, and ESRGAN upscalers (**Sber Real-ESRGAN x4**, **Real-ESRGAN x4+**, **4x-UltraSharp**).
- **Photo Restoration, Multi-Reference & Uncrop:** Built-in and custom presets (`presets.json`) for B&W restoration, scratch/dust removal, colorization, object removal, outpainting (**Uncrop**), **LoRA** support, and up to **3 reference images**.
- **HD Tiled Restore (`🧩`) & Retouching Tools:** Process high-resolution scans at full native resolution in overlapping tiles with seamless 4-sided blending; inspect and refine results with the **Before / After Slider (`◫`)**, **Changes Overlay (`◈`)**, and **Restore Brush (`🖌`)** with undo.
- **Batch Folder Processing (`Batch…`):** Process entire folders of images (including `TIFF`) for preset restoration or `2x` / `4x` upscaling with automatic aspect-ratio detection.
- **Instant Live Bilingual UI (`EN ↔ RU`) & Themes:** Zero-reload live language switching, keyboard shortcuts (`Ctrl+Enter`, `Ctrl+S`, `Ctrl+C`), generation history (`history.json`), and 3 built-in themes (Dark, Neutral Graphite, Light).

## Quick Installation

Download the latest release for your OS from the **[Releases](../../releases)** page:

* **Windows 10 / 11 (`x64`):** Run **`AM-Studio-v1.1.10-Setup.exe`** or unpack the portable `.zip` archive.
* **Ubuntu / Debian / Linux Mint (`amd64`):**
  ```bash
  sudo apt install ./am-studio_1.1.10_amd64.deb
  ```
* **Fedora / ALT Linux / openSUSE / RED OS (`x86_64`):**
  ```bash
  sudo dnf install ./am-studio-1.1.10-1.x86_64.rpm
  ```
* **macOS (`Apple Silicon M1–M5`):** Unpack **`AM-Studio-v1.1.10-macos-arm64.zip`** and move `AM-Studio.app` to `Applications`.

---

## System Requirements

* **OS:** Windows 10/11 (x64), Ubuntu 22.04–26.04 / Debian 12+ / Fedora / ALT Linux, macOS 13+ (Apple Silicon)
* **GPU:** Any GPU / iGPU with **Vulkan** support (AMD Radeon, NVIDIA, Intel) or **Apple Metal** (M1–M5)
* **RAM / VRAM:** 8–16 GB minimum (16–32 GB recommended for `9B` and `Q8_0` models)
