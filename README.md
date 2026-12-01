# notes

A personal, self-hosted Rocketbook for scrap paper.

Print a template onto the blank back of scrap printer paper, fold it in half, write
on it, then scan the QR code with your phone. The app straightens and cleans the
photo and keeps each sheet as images plus a PDF you can open or download from any
browser.

## Where it lives (production)

| What | Where |
|---|---|
| Web app | `http://67.217.63.103:8737` (same VPS as glub.chat) |
| Code | `/opt/notes` on the VPS (a clone of this repo) |
| Notes data | `/var/lib/notes` (sheets, folders, uploaded photos) |
| Upload key | `/var/lib/notes/upload_key.txt` |
| Service | systemd unit `notes` (`/etc/systemd/system/notes.service`) |

**Deploy an update** (run on the VPS as root):

```bash
cd /opt/notes && git pull && systemctl restart notes
```

Other useful commands:

```bash
systemctl status notes                # is it running?
journalctl -u notes -n 50 --no-pager  # recent logs / errors
cat /var/lib/notes/upload_key.txt     # key for adding a new device
```

If `requirements.txt` changed, also run `/opt/notes/.venv/bin/pip install -r /opt/notes/requirements.txt`
before restarting. If `deploy/notes.service` changed, copy it to `/etc/systemd/system/` and run
`systemctl daemon-reload` first.

Back up `/var/lib/notes` to keep every note. The code can always be re-cloned.

## How it works

**The sheet.** Letter, landscape, folded on the dotted line into two halves, **A**
(left) and **B** (right). Each half has:

- a QR code (top-right) holding a link like `http://67.217.63.103:8737/s/S3F9A1C07-A`
- three small square markers (ArUco) in the other corners, used to straighten the photo
- a small grey label `S3F9A1C07-A` with the sheet ID
- a plain title line between the corner marker and the QR code
- light ruled lines (college-ruled spacing): page A is ruled on the top half, with a faint
  dot grid below for sketches or graphs; page B is ruled down the whole page
- on page A, five folder circles `01`–`05` along the bottom edge (see Folders below)

**Sheet IDs** are `S` + random hex (8 digits on new sheets, about 4 billion
possibilities), so there's no numbering to keep in order; print a batch whenever.
Both halves of a sheet share the ID. The first batch was printed as S0001–S0050;
those are just 4-digit hex and keep working. A rescan replaces that page instead of
creating a duplicate.

Notes are listed **newest upload first**.

**Folders** are one level deep. Make one with **New folder**, then put notes in it
from a note's folder menu, or tap **Select** on the main page, pick several and use
**Move to…**. Notes not in a folder show on the main page. Searching from the main
page searches everything. Scanning from inside a folder files the note there.
Deleting a folder keeps its notes; they go back to the main page.

**Folder circles.** A folder can be linked to one of the circles `01`–`05` printed at the
bottom of page A (open the folder, pick the circle). Fill in that circle on the paper (a
filled dot, X or tick all work) and the scan is filed into that folder automatically. Two
filled circles, or a circle with no folder linked, files nothing and shows a notice. Only
sheets printed from the app after this feature was added are checked for circles (their IDs
are kept in `circle_sheets.json`); older sheets are never read for them.

**Scanning.** Point the iPhone camera at a half's QR code. It opens that sheet's page;
tap **Scan side A**, take the photo, done. You can photograph one half or the whole
unfolded sheet; the markers tell the server which halves are in the photo, and the
QR (if readable) confirms which sheet it is.

**Processing** (`app/scan.py`): find markers → warp each half flat at 200 DPI →
divide out lighting and paper tint (this also removes the faint mirrored print showing
through from the back) → whiten the background → hide the corner markers.

**Storage** is plain files, no database:

```
data/
  sheets/S3F9A1C07/
    meta.json        title, folder, dates, which sides exist
    A.jpg            cleaned page (what you see and what goes in the PDF)
    A.flat.jpg       straightened only, no cleanup ("unfiltered" link), useful for light pencil
    A.thumb.jpg
    originals/       every photo you uploaded
  unmatched/         photos where no markers were found
  folders.json       folder names and linked circles
  circle_sheets.json IDs of sheets printed with folder circles
  upload_key.txt     generated upload key (if NOTES_UPLOAD_KEY isn't set)
```

Back up the `data/` folder and you've backed up everything.

## Pages

| URL | What |
|---|---|
| `/` | All notes, newest first. Search, select several, download as one PDF. |
| `/f/<folder id>` | One folder. Rename or delete it. |
| `/s/S3F9A1C07-A` | One sheet (what the QR opens). Scan, rename, move to a folder, print, open/download PDF, delete. |
| `/print` | Make a template PDF of fresh random-ID sheets. |
| `/pdf/S3F9A1C07.pdf` | PDF of one sheet (side A then B). Add `?download=1` to download. |
| `/pdf?ids=S3F9A1C07,S0012` | Several sheets in one PDF. |
| `…pdf?layout=print` | Reprint layout: page A and B side by side on one landscape letter page, at original size, with the fold line. Print at 100%. |
| `/template.pdf?count=50` | Template sheets. |
| `/codes` | Code generator: type any text (e.g. a serial number), pick Data Matrix or QR, download PNG or SVG. |
| `/dm.png?text=M01CA09991` | Data Matrix image. Also `/dm.svg`, `/qr.png`, `/qr.svg`. Options: `label=1` (text below), `size=` (PNG px, default 600), `level=L/M/Q/H` (QR only), `download=1`. |

Viewing and downloading are open. **Uploading, renaming, folders and deleting need the
upload key.** Open `http://67.217.63.103:8737/?key=YOUR_KEY` once on each device (phone, work
PC); it's saved as a cookie. Or just tap Scan and type it when asked.

## Deploy on the VPS

```bash
sudo apt install -y python3-venv git
sudo git clone https://github.com/liminal-works/notes /opt/notes
cd /opt/notes
sudo python3 -m venv .venv
sudo .venv/bin/pip install -r requirements.txt

sudo cp deploy/notes.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now notes

sudo ufw allow 8737/tcp            # if you use ufw; open the port in your VPS firewall too
sudo cat /var/lib/notes/upload_key.txt   # your upload key
```

Then visit `http://67.217.63.103:8737/?key=<that key>` on your phone and on your work PC.
To add another device later, run `cat /var/lib/notes/upload_key.txt` on the VPS again.

It runs on port **8737** so it doesn't clash with anything already on 80/443 (glub.chat).

Update later with:

```bash
cd /opt/notes && sudo git pull && sudo .venv/bin/pip install -r requirements.txt && sudo systemctl restart notes
```

Logs: `journalctl -u notes -f`

### Settings (environment variables)

| Variable | Default |
|---|---|
| `NOTES_BASE_URL` | `http://67.217.63.103:8737`. Printed into the QR codes. |
| `NOTES_UPLOAD_KEY` | generated, stored in `data/upload_key.txt` |
| `NOTES_DATA_DIR` | `./data` (the systemd unit uses `/var/lib/notes`) |
| `NOTES_MAX_UPLOAD_MB` | `25` |

If the server's IP ever changes, update `NOTES_BASE_URL` and print new sheets. Notes
already uploaded are unaffected; old printed sheets just won't open the right page
from the phone camera anymore (you can still upload them with **Scan a sheet** on the
home page, which reads the sheet number from the photo's QR).

## Run locally

```bash
pip install -r requirements.txt
uvicorn app.main:app --port 8737
python -m app.template --count 5 -o sheets.pdf   # template without the server
```

## Printing tips

- Print at **Actual size / 100%**, landscape. Scaling still works (the markers define
  the geometry) but actual size is best.
- Run one test page to find which way the scrap paper goes in the tray.
- Pen works best. Very light pencil may get washed out by the cleanup; the
  "unfiltered" link on each page shows the straightened photo without cleanup.

## Code generator notes

- **Data Matrix** (`app/datamatrix.py`) is a small ECC 200 encoder written for this project:
  ASCII encodation, square sizes 10×10 to 52×52 (about 200 characters max), smallest size that
  fits. It was checked against the ISO 16022 worked example ("123456"), against ReportLab's
  encoder at every size, and against a real part label (`M01CA09991` produced the same 14×14
  symbol as the label).
- **QR** uses ReportLab's encoder, medium error correction by default.
- No login needed; the generator stores nothing.
