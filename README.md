# Script Factory Community

Offline, dependency-free development utilities extracted from the private Script Factory library. The Community edition intentionally includes 16 commands: CSV validation, conversion and reports (6), Unity project checks (5) and Roblox/Rojo project checks (5).

## Run
Requires Python 3.12+; no package installation or AI API.

```sh
python sf.py list
python sf.py run UN01 --path ./your-unity-project
python sf.py run RB02 --path ./your-rojo-project
python sf.py run BZ01 --path ./input.csv
python sf.py run BZ03 --path ./input.csv --output ./unique.csv
python sf.py run BZ03 --path ./input.csv --output ./unique.csv --apply
python -B -m unittest discover -s tests -v
```

All game checks are read-only and heuristic; no editor or game code is executed. CSV operations that create a new file require explicit --apply; existing files are not overwritten. CSV formula-like values are detected, not sanitized; inspect output before opening in a spreadsheet. JSON output may include local relative filenames and CSV headings: inspect before sharing. Only run on files you are authorized to read. This is not a comprehensive secret scanner or security audit. Code and configuration of the private edition, personal paths, VPS automation, binaries, project assets and logs are not included.

18 automated tests passed on Windows with Python 3.12. Other systems are not yet verified. No claim about public adoption or measured token savings.

License: MIT. See LICENSE.
