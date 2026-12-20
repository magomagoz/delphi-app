# .github/workflows/update-xg.yml
name: Aggiorna Cache xG Settimanale
on:
  schedule:
    - cron: "0 6 * * 2" # Ogni martedì alle 06:00 UTC
  workflow_dispatch: {}

permissions:
  contents: write

jobs:
  update-xg:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"
      - run: pip install -r requirements.txt
      - env:
          XG_API_KEY: ${{ secrets.XG_API_KEY }}
        run: python scripts/aggiorna_xg.py
      - run: |
          git config user.name "github-actions[bot]"
          git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
          git add xg_cache_stagione.csv
          git diff --staged --quiet || git commit -m "chore: aggiorna xg_cache_stagione.csv"
          git push
