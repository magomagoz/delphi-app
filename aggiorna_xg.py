#!/usr/bin/env python3
"""Aggiorna xg_cache_stagione.csv per Delphi Predictor Pro."""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUTPUT = REPO_ROOT / "xg_cache_stagione.csv"
OUTPUT_COLUMNS = ["Squadra", "xG_Fatti", "xG_Subiti", "Aggiornato_Il"]

TEAM_ALIASES: dict[str, str] = {
    "ac milan": "Milan",
    "milan": "Milan",
    "inter milan": "Inter",
    "internazionale": "Inter",
    "fc barcelona": "Barcelona",
    "barca": "Barcelona",
    "barça": "Barcelona",
    "atletico madrid": "Atletico Madrid",
    "atlético madrid": "Atletico Madrid",
    "atletico de madrid": "Atletico Madrid",
    "manchester city": "Man City",
    "man city": "Man City",
    "manchester united": "Man United",
    "man united": "Man United",
    "fc bayern munich": "Bayern Munich",
    "bayern munchen": "Bayern Munich",
    "bayern münchen": "Bayern Munich",
    "paris saint germain": "PSG",
    "paris saint-germain": "PSG",
    "paris sg": "PSG",
    "real betis": "Betis",
    "athletic club": "Athletic Bilbao",
    "wolverhampton wanderers": "Wolves",
    "nottingham forest": "Nott'm Forest",
    "fc koln": "Koln",
    "1. fc koln": "Koln",
    "1. fc köln": "Koln",
}


def normalizza_chiave(nome: str) -> str:
    s = " ".join(str(nome or "").strip().lower().replace("_", " ").split())
    return TEAM_ALIASES.get(s, s)


def normalizza_nome_squadra(nome: str) -> str:
    pulito = " ".join(str(nome or "").strip().split())
    alias = TEAM_ALIASES.get(pulito.lower().replace("_", " "))
    return alias if alias else pulito


def _parse_float(val: Any) -> float | None:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return None
    s = str(val).strip().replace(",", ".")
    if not s:
        return None
    try:
        num = float(s)
    except ValueError:
        return None
    if num < 0 or num > 15:
        return None
    return round(num, 3)


def _estrai_records_da_json(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, dict):
        for key in ("data", "teams", "results", "items"):
            if isinstance(payload.get(key), list):
                payload = payload[key]
                break
    if not isinstance(payload, list):
        raise ValueError("Payload JSON non valido: attesa una lista di squadre.")

    records: list[dict[str, Any]] = []
    for item in payload:
        if not isinstance(item, dict):
            continue
        squadra = (
            item.get("Squadra")
            or item.get("squadra")
            or item.get("team")
            or item.get("name")
        )
        xg_f = (
            item.get("xG_Fatti")
            or item.get("xg_fatti")
            or item.get("xGF")
            or item.get("xgf")
            or item.get("xg_for")
        )
        xg_s = (
            item.get("xG_Subiti")
            or item.get("xg_subiti")
            or item.get("xGA")
            or item.get("xga")
            or item.get("xg_against")
        )
        records.append({"Squadra": squadra, "xG_Fatti": xg_f, "xG_Subiti": xg_s})
    return records


def carica_sorgente_json(url: str, api_key: str | None = None, timeout: float = 15.0) -> pd.DataFrame:
    headers = {"Accept": "application/json", "User-Agent": "DelphiPredictorPro/1.0"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
        headers["X-API-Key"] = api_key

    req = Request(url, headers=headers, method="GET")
    try:
        with urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8-sig")
    except (HTTPError, URLError, TimeoutError) as exc:
        raise RuntimeError(f"Errore fetch feed xG da {url}: {exc}") from exc

    payload = json.loads(raw)
    records = _estrai_records_da_json(payload)
    return pd.DataFrame(records)


def carica_sorgente_csv(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"File sorgente CSV non trovato: {path}")
    df = pd.read_csv(path, sep=None, engine="python", encoding="utf-8-sig")
    df.columns = [str(c).strip() for c in df.columns]

    rename_map: dict[str, str] = {}
    for col in df.columns:
        low = col.lower()
        if low in {"squadra", "team", "name"}:
            rename_map[col] = "Squadra"
        elif low in {"xg_fatti", "xgf", "xg_for", "xg for"}:
            rename_map[col] = "xG_Fatti"
        elif low in {"xg_subiti", "xga", "xg_against", "xg against"}:
            rename_map[col] = "xG_Subiti"
    return df.rename(columns=rename_map)


def pulisci_dataframe_xg(df_raw: pd.DataFrame, timestamp: str) -> pd.DataFrame:
    required = {"Squadra", "xG_Fatti", "xG_Subiti"}
    if not required.issubset(set(df_raw.columns)):
        mancanti = sorted(required - set(df_raw.columns))
        raise ValueError(f"Colonne mancanti nella sorgente xG: {', '.join(mancanti)}")

    rows: list[dict[str, Any]] = []
    for _, r in df_raw.iterrows():
        nome = normalizza_nome_squadra(r.get("Squadra", ""))
        xg_f = _parse_float(r.get("xG_Fatti"))
        xg_s = _parse_float(r.get("xG_Subiti"))
        if not nome or xg_f is None or xg_s is None:
            continue
        rows.append(
            {
                "_key": normalizza_chiave(nome),
                "Squadra": nome,
                "xG_Fatti": xg_f,
                "xG_Subiti": xg_s,
                "Aggiornato_Il": timestamp,
            }
        )

    if not rows:
        return pd.DataFrame(columns=OUTPUT_COLUMNS)

    df_clean = pd.DataFrame(rows).drop_duplicates(subset=["_key"], keep="last")
    return df_clean


def merge_con_cache_esistente(df_nuovi: pd.DataFrame, output_path: Path, replace_all: bool) -> pd.DataFrame:
    if replace_all or not output_path.exists():
        merged = df_nuovi.copy()
    else:
        try:
            df_old = pd.read_csv(output_path, encoding="utf-8-sig")
        except Exception:
            df_old = pd.DataFrame(columns=OUTPUT_COLUMNS)

        if df_old.empty or "Squadra" not in df_old.columns:
            merged = df_nuovi.copy()
        else:
            df_old = df_old.copy()
            df_old["_key"] = df_old["Squadra"].apply(normalizza_chiave)
            df_old["xG_Fatti"] = df_old["xG_Fatti"].apply(_parse_float)
            df_old["xG_Subiti"] = df_old["xG_Subiti"].apply(_parse_float)
            df_old = df_old.dropna(subset=["_key", "xG_Fatti", "xG_Subiti"])
            if "Aggiornato_Il" not in df_old.columns:
                df_old["Aggiornato_Il"] = ""

            nuove_chiavi = set(df_nuovi["_key"]) if not df_nuovi.empty else set()
            df_old_mantenuti = df_old[~df_old["_key"].isin(nuove_chiavi)]
            merged = pd.concat([df_old_mantenuti, df_nuovi], ignore_index=True)

    if merged.empty:
        return pd.DataFrame(columns=OUTPUT_COLUMNS)

    merged = merged.drop_duplicates(subset=["_key"], keep="last").sort_values("Squadra", kind="mergesort")
    return merged[OUTPUT_COLUMNS].reset_index(drop=True)


def scrittura_atomica_csv(df: pd.DataFrame, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".xg_cache_", suffix=".csv", dir=str(output_path.parent))
    os.close(fd)
    tmp_path = Path(tmp_name)
    try:
        df.to_csv(tmp_path, index=False, encoding="utf-8")
        os.replace(tmp_path, output_path)
    finally:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Aggiorna xg_cache_stagione.csv")
    parser.add_argument(
        "--source-csv",
        default=os.getenv("XG_SOURCE_CSV", ""),
        help="Percorso di un CSV grezzo di ingresso (opzionale).",
    )
    parser.add_argument(
        "--feed-url",
        default=os.getenv("XG_FEED_URL", ""),
        help="URL JSON di un feed/API xG (opzionale).",
    )
    parser.add_argument(
        "--output",
        default=os.getenv("XG_CACHE_OUTPUT", str(DEFAULT_OUTPUT)),
        help="Percorso di output del CSV di cache.",
    )
    parser.add_argument(
        "--replace-all",
        action="store_true",
        help="Sostituisce l'intera cache invece di fare merge incrementale.",
    )
    parser.add_argument(
        "--allow-empty",
        action="store_true",
        help="Non fallisce con exit code 1 se non ci sono nuove righe valide.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    output_path = Path(args.output)
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    api_key = os.getenv("XG_API_KEY")

    try:
        if args.feed_url:
            df_raw = carica_sorgente_json(args.feed_url, api_key=api_key)
        elif args.source_csv:
            df_raw = carica_sorgente_csv(Path(args.source_csv))
        else:
            print(
                "Nessuna sorgente xG configurata (imposta XG_FEED_URL o XG_SOURCE_CSV).",
                file=sys.stderr,
            )
            return 2

        df_nuovi = pulisci_dataframe_xg(df_raw, timestamp=timestamp)
        if df_nuovi.empty and not args.allow_empty:
            print("Nessun record xG valido trovato nella sorgente.", file=sys.stderr)
            return 1

        df_finale = merge_con_cache_esistente(df_nuovi, output_path=output_path, replace_all=args.replace_all)
        scrittura_atomica_csv(df_finale, output_path=output_path)
    except Exception as exc:
        print(f"Errore aggiornamento xG: {exc}", file=sys.stderr)
        return 1

    print(f"Aggiornati {len(df_nuovi)} record; cache totale: {len(df_finale)} squadre -> {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
