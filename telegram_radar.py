import os
import sys
from datetime import datetime, timezone
import pandas as pd
import requests

FILE_DB_CALCIO = "database_pro_stagione_in_corso.csv"
LEGHE_GOLD = {"BL1", "SA", "PD", "ELC", "FL1", "PPL"}


def invia_messaggio_telegram(testo: str) -> None:
    token = (os.environ.get("TELEGRAM_TOKEN") or "").strip()
    chat_id = (os.environ.get("TELEGRAM_CHAT_ID") or "").strip()

    if not token or not chat_id:
        raise RuntimeError("Variabili TELEGRAM_TOKEN o TELEGRAM_CHAT_ID mancanti.")

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    resp = requests.post(
        url,
        json={"chat_id": chat_id, "text": testo, "parse_mode": "HTML"},
        timeout=15,
    )
    if resp.status_code != 200:
        raise RuntimeError(f"Errore Telegram HTTP {resp.status_code}: {resp.text}")

    payload = resp.json()
    if not payload.get("ok"):
        raise RuntimeError(f"Telegram ha rifiutato l'invio: {payload}")


def costruisci_report_radar(giorni_anticipo: int = 3) -> str:
    oggi_utc = datetime.now(timezone.utc).strftime("%d/%m/%Y")

    if not os.path.exists(FILE_DB_CALCIO):
        return f"<b>Radar Delphi ({oggi_utc})</b>\nDatabase calcio non trovato."

    df = pd.read_csv(FILE_DB_CALCIO)
    if df.empty:
        return f"<b>Radar Delphi ({oggi_utc})</b>\nDatabase calcio vuoto."

    df["Date_dt"] = pd.to_datetime(df["Date"], utc=True, errors="coerce")
    now = pd.Timestamp.now(tz="UTC").normalize()
    limite = now + pd.Timedelta(days=giorni_anticipo)

    filtri = df[
        df["League"].isin(LEGHE_GOLD)
        & df["Status"].isin(["TIMED", "SCHEDULED"])
        & (df["Date_dt"].dt.normalize() >= now)
        & (df["Date_dt"].dt.normalize() <= limite)
    ].sort_values("Date_dt")

    if filtri.empty:
        return (
            f"<b>Radar Delphi ({oggi_utc})</b>\n"
            f"Nessun match Gold in programma nei prossimi {giorni_anticipo} giorni."
        )

    righe = [f"<b>Radar Delphi - Prossimi {giorni_anticipo}gg ({oggi_utc})</b>"]
    for _, r in filtri.head(20).iterrows():
        data_str = r["Date_dt"].tz_convert("Europe/Rome").strftime("%d/%m %H:%M")
        righe.append(f"• {data_str} | {r['League']}: {r['HomeTeam']} vs {r['AwayTeam']}")
    return "\n".join(righe)


if __name__ == "__main__":
    try:
        messaggio = costruisci_report_radar(giorni_anticipo=3)
        invia_messaggio_telegram(messaggio)
        print("Messaggio Telegram inviato con successo.")
    except Exception as exc:
        print(f"ERRORE invio Telegram: {exc}", file=sys.stderr)
        sys.exit(1)
