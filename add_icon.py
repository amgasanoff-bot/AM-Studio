p = "/home/albert/am-studio-src/build_deb.sh"
txt = open(p).read()
icon_block = """mkdir -p "$PKG_DIR/usr/share/icons/hicolor/scalable/apps"
cat << 'SVG' > "$PKG_DIR/usr/share/icons/hicolor/scalable/apps/am-studio.svg"
<svg xmlns="http://w3.org" viewBox="0 0 128 128">
  <rect x="8" y="8" width="112" height="112" rx="26" fill="#181a1f" stroke="#e53935" stroke-width="6"/>
  <path d="M36 36 L64 94 L92 36" fill="none" stroke="#ffffff" stroke-width="11" stroke-linecap="round" stroke-linejoin="round"/>
  <path d="M46 58 H82" fill="none" stroke="#e53935" stroke-width="10" stroke-linecap="round"/>
</svg>
SVG
"""
if "am-studio.svg" not in txt:
    txt = txt.replace("dpkg-deb --build", icon_block + "\ndpkg-deb --build", 1)
    txt = txt.replace("Icon=applications-graphics", "Icon=am-studio")
    open(p, "w").write(txt)
