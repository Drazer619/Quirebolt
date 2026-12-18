"""Run in a fresh Python 3.11 environment. Requires makensis for the installer."""

from pathlib import Path
import os, subprocess, sys, hashlib

os.chdir(Path(__file__).parent)
if (
    hashlib.sha256(Path("tessdata/eng.traineddata").read_bytes()).hexdigest()
    != "7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2"
):
    raise RuntimeError("Unexpected English OCR data")
if "--package-only" not in sys.argv:
    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--noupx",
        "--onedir",
        "--windowed",
        "--name",
        "Quirebolt",
        "--icon",
        "quirebolt.ico",
        "--add-data",
        "tessdata:tessdata",
        "--add-data",
        "LICENSE:.",
        "--add-data",
        "notices:notices",
        "--add-data",
        "NOTICE.md:.",
        "--exclude-module",
        "numpy",
        "--exclude-module",
        "PIL",
        "--exclude-module",
        "tkinter",
        "--exclude-module",
        "onnxruntime",
        "--exclude-module",
        "pymupdf4llm",
        "--exclude-module",
        "pymupdf_layout",
        "--exclude-module",
        "fontTools",
        "--exclude-module",
        "matplotlib",
        "quirebolt.py",
    ]
    subprocess.run(cmd, check=True)
folder = Path("dist/Quirebolt")
assert (folder / "Quirebolt.exe").exists()
files = list(folder.rglob("*"))
with open("build/uninstall.nsh", "w", encoding="utf-8") as script:
    for p in files:
        if p.is_file():
            print(f'Delete "$INSTDIR\\{p.relative_to(folder)}"', file=script)
    for p in sorted(files, key=lambda x: len(x.parts), reverse=True):
        if p.is_dir():
            print(f'RMDir "$INSTDIR\\{p.relative_to(folder)}"', file=script)
subprocess.run(
    [os.getenv("MAKENSIS", "makensis.exe"), "/V2", "installer.nsi"], check=True
)
