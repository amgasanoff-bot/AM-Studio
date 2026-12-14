#!/bin/bash
set -e

VERSION="1.1.6"
PKG_DIR="$HOME/AM-Studio-git/pkg/am-studio_${VERSION}_amd64"

rm -rf "$PKG_DIR"
mkdir -p "$PKG_DIR/DEBIAN"
mkdir -p "$PKG_DIR/usr/bin"
mkdir -p "$PKG_DIR/usr/lib/am-studio"
mkdir -p "$PKG_DIR/usr/share/applications"

cp "$HOME/AM-Studio-git/am_studio.py" "$HOME/AM-Studio-git/model_manager.py" "$HOME/AM-Studio-git/i18n.py" "$HOME/AM-Studio-git/presets.py" "$HOME/AM-Studio-git/help_guide.py" "$PKG_DIR/usr/lib/am-studio/"
cp "$HOME/AM-Studio-git/sd-cli" "$PKG_DIR/usr/lib/am-studio/sd-cli"
chmod +x "$PKG_DIR/usr/lib/am-studio/sd-cli"

cat << CTRL > "$PKG_DIR/DEBIAN/control"
Package: am-studio
Version: ${VERSION}
Section: graphics
Priority: optional
Architecture: amd64
Depends: python3, python3-pyqt6, libvulkan1, mesa-vulkan-drivers
Homepage: https://github.com/amgasanoff-bot/AM-Studio
Maintainer: Albert <albert@local>
Description: AM-Studio - Native Linux GUI for stable-diffusion.cpp (Vulkan)
 Fast local AI image generation and photo editing studio optimized for AMD Radeon iGPUs and discrete GPUs via Vulkan.
CTRL

cat << BIN > "$PKG_DIR/usr/bin/am-studio"
#!/bin/bash
exec python3 /usr/lib/am-studio/am_studio.py "\$@"
BIN
chmod +x "$PKG_DIR/usr/bin/am-studio"

cat << DESK > "$PKG_DIR/usr/share/applications/am-studio.desktop"
[Desktop Entry]
Name=AM-Studio
Comment=Локальная генерация и редактирование изображений (Vulkan)
Exec=am-studio
Icon=am-studio
Terminal=false
Type=Application
Categories=Graphics;2DGraphics;RasterGraphics;
Keywords=AI;Stable Diffusion;Vulkan;Image;
DESK

mkdir -p "$PKG_DIR/usr/share/icons/hicolor/scalable/apps"
cat << 'SVG' > "$PKG_DIR/usr/share/icons/hicolor/scalable/apps/am-studio.svg"
<svg xmlns="http://w3.org" viewBox="0 0 128 128">
  <rect x="8" y="8" width="112" height="112" rx="26" fill="#181a1f" stroke="#2d3139" stroke-width="4"/>
  <path d="M36 34 L64 90 L92 34 M47 58 H81" fill="none" stroke="#f3f4f6" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/>
  <circle cx="64" cy="103" r="6" fill="#e53935"/>
</svg>
SVG

dpkg-deb --build "$PKG_DIR" "$HOME/AM-Studio-git/am-studio_${VERSION}_amd64.deb"
echo "--------------------------------------------------"
echo "Готово! Пакет собран: $HOME/AM-Studio-git/am-studio_${VERSION}_amd64.deb"
ls -lh "$HOME/AM-Studio-git/am-studio_${VERSION}_amd64.deb"
