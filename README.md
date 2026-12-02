# Study Icon Atlas (local, private)
Same idea as Agents Atlas, but for Study Icon student applications.

- Source: newest `Applications_*.csv` (rows with Project = "Study Icon"), from `../` or `../../all erp data/`.
- Rebuild: `python3 build/build.py [file.csv]` (needs `cryptography`). Writes encrypted `docs/data.enc`; plaintext copy in `_plain/` (never publish).
- Key: `atlas_key.txt` + `atlas_salt.bin` (never publish). Passport numbers are not loaded into the site.
- Run: `cd docs && python3 -m http.server 8791 --bind 127.0.0.1` then open http://127.0.0.1:8791
- Views: Map (universities / campus cities / branches; size and colour metrics; "filter to map view"), Insights, Tables (universities, countries, branches, advisers, courses, intakes, sources, cities, tags, university x branch), Records (sort, CSV export).
- Geocoding: `build/geo.py` (university, city and branch coordinates are city-level and hand-entered; branch pins for Nawan and Makhdum Pur are guesses).
- Not mapped: 324 rows with no university, plus Graduex, IBS, EMA, "School of Business & Management".
- Campus-city layer only covers the ~40% of applications whose course name lists a city.
