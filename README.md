# Quirebolt

A free, open-source PDF editor for Windows. Runs offline with no account, ads or subscription.

**[Download the Windows x64 installer](https://github.com/Drazer619/Quirebolt/releases/latest/download/Quirebolt-1.0.1-Setup.exe)** · [Source](https://github.com/Drazer619/Quirebolt) · [Report an issue](https://github.com/Drazer619/Quirebolt/issues)

![Quirebolt showing an editable practice PDF](workspace.png)

## Quick start

Run the installer on Windows 10 or 11 (x64). This community build is unsigned. Check the release SHA-256 before opening it. Installation is per user. Open Quirebolt from the Start menu or desktop. You can also use **Open with** on a PDF. To make it your default, use Windows Settings → Apps → Default apps. Uninstall through Installed apps.

Choose **Try the guide** for a two-page practice PDF. Drop a PDF into the window, or drop multiple PDFs and images to combine them. Ctrl+S saves a separate copy. The original stays intact.

- **Read** with thumbnails, outline navigation, full-document search, inverted page colors and focus mode.
- **Edit** horizontal text runs, add text and pictures, fill common form fields or draw a signature.
- **Review** with freehand ink, highlights, strikeouts, underlining, boxes and comments. Undo and redo are local to the open document.
- **Organize** pages by moving, rotating, duplicating, cropping, deleting, inserting or extracting them. Append other files from Pages.
- **Split PDF** creates a new folder with one file per page, groups of N pages or a file for each range, such as `1-3,4,5-9`.
- **Compress PDF** offers lossless optimization and three image quality presets. Compare sizes before saving. If there is no saving, it leaves the output untouched.
- **Export** text, page images, password-protected PDFs or searchable English scans. Print, add page numbers, watermark pages or clear standard metadata.
- **Shortcuts** include Ctrl+F for search, F3 for next match, two-finger pinch or Ctrl+wheel for zoom, Ctrl+0 for fit page, Ctrl+1 for fit width, Ctrl+Z and Ctrl+Y for undo and redo, and F11 for focus.

## Limits and privacy

No built-in cloud sync, telemetry or network service. Files saved to a synced folder are subject to that folder's settings. The app uses memory for undo snapshots. Large documents can be slow.

Existing text replacement fits a standard font to a horizontal Latin text run. Complex scripts, unusual encodings and layout may require manual correction. OCR rasterizes selected pages, flattening their interactive content. Check recognition results. Drawn signatures are visual marks. Rewriting digitally signed files can invalidate their signatures.

Cropping hides content. Area redaction removes intersecting page content but does not sanitize the entire file. Check for sensitive text, layers, form data, metadata, attachments and comments independently before sharing. Keep your original.

## Run and build

Use a clean Windows x64 Python 3.11 virtual environment.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe quirebolt.py
.\.venv\Scripts\python.exe -m unittest -v
```

For an installer, put NSIS 3 on PATH or set the MAKENSIS environment variable to the full path of makensis.exe. The release uses PyInstaller 6.22.3. The English Tesseract data is bundled in tessdata. The build script checks its SHA-256.

```powershell
.\.venv\Scripts\python.exe -m pip install pyinstaller==6.22.3
.\.venv\Scripts\python.exe build.py
```

The dist folder contains the app and installer. Run the executable with `--check` for a local rendering, OCR, compression and encryption smoke test. Success returns exit code 0. The form test additionally checks the PDF field tree if pypdf is installed.

## License

[GNU AGPL version 3](LICENSE). See [third-party notices and source locations](NOTICE.md). Contributions and reproducible bug reports are welcome. Please use synthetic example PDFs in public issues.
