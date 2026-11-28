# ielecssol — customizable solar dashboard

A self-contained solar monitoring dashboard inspired by the "Solary" reference:
warm-dark UI, sidebar, live KPIs, a real solar-array photo, monthly generation,
energy chart and panel points. It ships with the **ielecssol** logo, the
"innovating energy, the solar way" tagline and a gold accent, and everything can
be re-branded from inside the app. All data is saved locally (and optionally in
a database).

## Run it

**Option A — just open the app**

Double-click `index.html`. Everything works; data is saved in this browser.

**Option B — full version with a database (recommended)**

1. Install Python 3 and Flask once:

   ```
   python -m pip install -r requirements.txt
   ```

2. Double-click **START-DASHBOARD.bat** in the parent `dashbord` folder
   (or run `python server.py` inside this folder).
3. Open <http://localhost:8000>.

Now every change is written to `data/dashboard.db` via `server.py` **and** kept in
the browser, so nothing is lost.

## Customize (no coding)

Click the gear button (top-right) or **Settings** in the sidebar:

- **Brand** — dashboard name, tagline, page heading, browser tab title, footer,
  your name/role, and **logo upload** (PNG/JPG/SVG). The bundled ielecssol logo
  is used until you replace or clear it.
- **Appearance** — theme (Warm charcoal / Midnight / Daylight), **accent color**
  (presets or custom picker), secondary color, **page background photo** with
  opacity, and the **solar array photo** used in the hero stage.
- **Data** — saved readings, server sync status, **Export / Import JSON** backup,
  clear readings, reset everything.

Every change applies instantly and is saved automatically.

## Saving data

Click **Log reading** (top-right) to save a reading for an existing panel point or
create a new one: capacity, yield today, status and a note. The KPIs, totals,
panel count and points list recalculate immediately.

- Saved in `localStorage` (key `shivamSolar.v1`).
- Synced to `data/dashboard.db` when running through `server.py`.
- Portable via **Customize → Data → Export JSON**.

## Go live / deploy

**Static hosting (free, fastest)** — upload the `shivam-dashboard` folder to
Netlify Drop, Vercel or GitHub Pages. You get a public URL immediately. Data then
saves per browser (use Export/Import to move it).

**Hosted with shared data** — deploy `server.py` + this folder to Render,
Railway or PythonAnywhere, set the start command to `python server.py` (it reads
`PORT` automatically), and the dashboard keeps using `/api/state`. All visitors
then share the same saved state.

## Folder map

```
shivam-dashboard/
  index.html                dashboard UI + customization + data saving
  server.py                 Flask server, SQLite persistence, serves the app
  requirements.txt          Flask dependency
  assets/favicon.svg
  assets/logo-ielecssol.png ielecssol wordmark (transparent PNG)
  assets/solar-panels.jpg   real solar array photo (hero + page backdrop)
  data/                     created on first run (dashboard.db)
```

`START-DASHBOARD.bat` sits one level up, in `dashbord/`, and starts everything for you.

## Credits

- **ielecssol logo** — supplied brand artwork, used with the dashboard.
- **Solar array photograph** — Unsplash, photo id `photo-1719848575774-897ac64a13fd`
  (<https://images.unsplash.com/photo-1719848575774-897ac64a13fd>). Replace it any
  time from **Customize → Appearance**.

## Notes

- The old `app.py` and the `solaarsense` project in `dashbord/` are untouched.
- Existing browser data is upgraded automatically: the brand, logo, gold accent
  and real photo are applied while your custom logo, colors, sites and readings
  are kept. The storage key stays `shivamSolar.v1` for compatibility.
- To change default colors, sites or readings permanently for a fresh install,
  edit the `defaults()` object near the top of the script in `index.html`.
