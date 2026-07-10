# Photo Organizer (Local)

A simple, offline desktop app for Windows/Mac/Linux that organizes your photos and videos into date-based folders. Built with Python and Tkinter — everything runs locally, no internet or cloud upload required.

![Photo Organizer screenshot](APP UI.png)

## Features

* **Date-based organization** — Sorts media into folders named `YYYYMMDD` (e.g. `20240115`) based on EXIF capture date, falling back to the file's modification date.
* **Smart Event Detection** — Optionally groups photos taken within a few days of each other into a single multi-day event folder (e.g. a trip spanning `20240115-20240120`).
* **True Duplicate Detection** — Flags byte-for-byte identical file copies and shows a count per folder in the preview.
* **Copy or Move** — Choose whether to copy files (leaving originals untouched) or move them.
* **Preview before organizing** — See exactly what will happen in a 4-column preview, with checkboxes to include or skip individual folders.
* **Non-freezing UI** — Scanning and organizing run in the background with a live progress bar.

## Supported Formats

**Images:** jpg, jpeg, png, gif, bmp, tiff, webp

**Videos:** mp4, mov, avi, mkv, wmv, flv, webm, m4v, 3gp, mts, m2ts, vob, ogv, ts, asf

## Requirements

* Python 3.10 or newer
* [Pillow](https://pypi.org/project/Pillow/) (for reading image EXIF data)

Tkinter (the GUI toolkit) is bundled with Python on Windows and macOS, so no separate install is needed there. On Linux it's often a separate package — if you get a "No module named 'tkinter'" error, install it with sudo apt-get install python3-tk (Debian/Ubuntu) or the equivalent for your distro.

## Installation

1. Clone this repository:

```bash
   git clone https://github.com/siddheshkarekar/photo-organizer.git
   cd photo-organizer
   ```

2. Install the dependency:

```bash
   pip install -r requirements.txt
   ```

## Usage

Run the app:

```bash
python photo\_organizer.py
```

On Windows you can also double-click `run\_photo\_organizer.bat`. On Mac/Linux, use `run\_photo\_organizer.sh`.

Then:

1. Select your **Source Folder** (where your photos currently are).
2. Select your **Destination Folder** (where organized folders will be created).
3. Choose your options (Copy vs. Move, Smart Event Detection, Duplicate Detection, etc.).
4. Click **Preview Changes** to see the proposed folders.
5. Uncheck any folders you want to skip.
6. Click **Organize Photos**.

## Notes

* Some photos with corrupt EXIF data may trigger a harmless warning; the app handles these gracefully and falls back to the file's modification date.
* Duplicate detection identifies *exact* identical copies only — not visually similar shots (e.g. burst photos or re-compressed versions).

## License

Released under the MIT License. See [LICENSE](LICENSE) for details.

