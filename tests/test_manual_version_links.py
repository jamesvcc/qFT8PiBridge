"""Ensure the public manual links remain aligned with VERSION."""
from pathlib import Path
root=Path(__file__).resolve().parents[1]
version=(root/'VERSION').read_text().strip()
for path in ('README.md','docs/index.md'):
    text=(root/path).read_text()
    for extension in ('pdf','epub'):
        expected=f'https://github.com/jamesvcc/qFT8PiBridge/releases/download/v{version}/qFT8-Pi-Bridge-manual.{extension}'
        assert expected in text, f'{path}: update {extension} link for {version}'
print('PASS: public manual links match appliance version')
