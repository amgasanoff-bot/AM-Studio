**[English](README.md) | [Русский](README.ru.md)**

# AM-Studio (`v0.3.0-alpha`)


**AM-Studio** is a lightweight native Linux desktop GUI (Debian / Ubuntu / Kubuntu) for local image generation and photo editing/restoration powered by **Vulkan** — with zero PyTorch/CUDA bloat or manual C++ compilation required.

The `.deb` package bundles a pre-compiled `stable-diffusion.cpp` Vulkan binary (`sd-cli`) with full support for AMD Radeon, NVIDIA, and Intel GPUs as well as GGUF quantized models.


![AM-Studio Interface](screenshot.png)

---

## Key Features (`v0.3.0-alpha`)

* **Built-in Model Manager (1-Click Download):**
  * Download ready-to-use quantized builds right inside the app (`Fibo 2.0 Edit Turbo Q4_K_M / Q8_0`, `FLUX.1-schnell Q4_K_S`, `SDXL-Turbo 1.0`) along with all required encoders (`Qwen3-VL-4B`, `CLIP-L`, `T5-XXL`) and `VAE` files (`flux2-vae`, `ae.safetensors`).
  * Displays installed status (`● INSTALLED`), real-time download speed, and safe model removal to free disk space.
* **Text-to-Image & Photo Editing / Restoration:**
  * Supports both **Text to Image** (`txt2img`) and **Edit Photo** (`img2img` / instruction-based reference editing via `--ref-image`).
  * Includes **6 built-in editing presets** (B&W photo restoration & colorization, denoising & sharpening, studio portrait background blur, natural retouch, 35mm film color grading, background cleanup).
* **Smart Auto-Configuration:**
  * Automatically selects matching `VAE`, `CLIP-L`, `LLM`, and `LLM Vision` components when switching base models.
  * Automatically hides irrelevant controls (e.g., `Strength` slider is shown only for `SDXL` and hidden for `Fibo 2.0` / `FLUX`).
* **Bilingual UI (`EN` / `RU`):**
  * Automatically detects your Linux system locale on first launch and provides a one-click `EN / RU` toggle in the header.
* **Local Output Gallery & Preview:**
  * Built-in output strip (`~/AM-Studio/outputs`), full-resolution preview, drag-and-drop image loading, and quick export.


---

---

## Quick Installation (Debian / Ubuntu / Kubuntu)

1. Download **`am-studio_0.3.0-alpha_amd64.deb`** from the [Releases](../../releases) page.
2. Install the package (dependencies `python3-pyqt6` and `libvulkan1` are resolved automatically):

```bash
sudo apt install ./am-studio_0.3.0-alpha_amd64.deb
```

3. Launch **AM-Studio** from your desktop application menu or via terminal:

```bash
am-studio
```


---

---

## Recommended Model Settings

| Model | Mode | Steps | CFG Scale | Notes |

| :--- | :--- | :---: | :---: | :--- |
| **Fibo 2.0 Edit Turbo (`Q4_K_M` / `Q8_0`)** | Edit Photo / Text | `4–6` | `1.0` | Best for instruction-based photo restoration & editing |
| **FLUX.1-schnell (`Q4_K_S`)** | Text to Image | `4` | `1.0` | High photorealistic detail |
| **SDXL-Turbo 1.0 (`fp16`)** | Text / `img2img` | `4` | `1.0–1.5` | Ultra-fast generation, supports negative prompts |

--- | :--- | :---: | :---: | :--- |
| **Fibo 2.0 Edit Turbo (`Q4_K_M` / `Q8_0`)** | Edit Photo / Text | `4–6` | `1.0` | Best for instruction-based photo restoration & editing |
| **FLUX.1-schnell (`Q4_K_S`)** | Text to Image | `4` | `1.0` | High photorealistic detail |
| **SDXL-Turbo 1.0 (`fp16`)** | Text / `img2img` | `4` | `1.0–1.5` | Ultra-fast generation, supports negative prompts |


---

---

## System Requirements

* **OS:** Ubuntu 24.04 / 25.04 / 26.04, Kubuntu, Debian 12+ (`amd64`)
* **GPU:** Any GPU / iGPU with **Vulkan** support (tested on AMD Radeon 890M RDNA 3.5)
* **RAM / VRAM:** 16 GB minimum (24–32 GB recommended for `Q8_0` builds)
