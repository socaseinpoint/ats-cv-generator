# cv-generator

Single-column, ATS-safe CV generator. **Data and presentation are separate:**

![Example output](examples/cv.designer.png)

*Generated from [`examples/cv.designer.json`](examples/cv.designer.json) → [`examples/cv.designer.pdf`](examples/cv.designer.pdf).*


- `template.html` — structure + inline CSS only. No personal data.
- `cv.example.json` — data schema with placeholder values. Copy to your own `cv.json`.
- `render.py` — fills the template from data, renders to PDF via headless Chrome.

The rendered PDF is a disposable artifact — re-generate it any time from data + template.

## Requirements

- Python 3 (stdlib only, no packages)
- Google Chrome / Chromium (headless `--print-to-pdf`)

## Usage

```bash
# 1. copy the example and fill in your data
cp cv.example.json cv.json

# 2. render (defaults: cv.example.json -> out/cv.pdf)
python3 render.py cv.json -o out/cv.pdf
```

A valid PDF is ~100 KB+. A ~20 KB file is usually a Chrome error page — check the data/template.

### Chrome path

Defaults to macOS Google Chrome. Override for other OSes:

```bash
CHROME=/usr/bin/chromium python3 render.py cv.json
```

## Data shape

See `cv.example.json`. Sections: header (name, title, location, contacts),
summary, skills (grouped), experience (jobs with bullets), languages.
Bullet and summary strings may contain inline HTML (e.g. `<strong>`).

More samples live in `examples/` (e.g. `examples/cv.designer.json`).

## Tests

Stdlib `unittest`, no dependencies:

```bash
python3 -m unittest discover -s tests -v
```

The PDF smoke test is skipped automatically when Chrome is not installed.

## License

MIT — see `LICENSE`.
