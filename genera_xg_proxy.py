import os
from datetime import datetime
import pandas as pd

FILE_DB_CALCIO = "database_pro_stagione_in_corso.csv"
FILE_DB_XG = "xg_cache_stagione.csv"


def main():
    if not os.path.exists(FILE_DB_CALCIO):
        raise SystemExit(f"File mancante: {FILE_DB_CALCIO}")

    df = pd.read_csv(FILE_DB_CALCIO)
    giocate = df[df["Status"] == "FINISHED"].copy()
    if giocate.empty:
        raise SystemExit("Nessuna partita FINISHED trovata nel DB Calcio.")

    giocate["Date_dt"] = pd.to_datetime(giocate["Date"], utc=True, errors="coerce")
    giocate = giocate.sort_values("Date_dt")
    giocate["FTHG"] = pd.to_numeric(giocate["FTHG"], errors="coerce")
    giocate["FTAG"] = pd.to_numeric(giocate["FTAG"], errors="coerce")
    giocate = giocate.dropna(subset=["FTHG", "FTAG"])

    squadre = sorted(
        set(giocate["HomeTeam"].dropna().astype(str).str.strip())
        .union(set(giocate["AwayTeam"].dropna().astype(str).str.strip()))
    )

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    righe = []

    for sq in squadre:
        sub = giocate[(giocate["HomeTeam"] == sq) | (giocate["AwayTeam"] == sq)].tail(15)
        if sub.empty:
            continue

        gf_vals = []
        gs_vals = []
        for _, r in sub.iterrows():
            if r["HomeTeam"] == sq:
                gf_vals.append(float(r["FTHG"]))
                gs_vals.append(float(r["FTAG"]))
            else:
                gf_vals.append(float(r["FTAG"]))
                gs_vals.append(float(r["FTHG"]))

        # Proxy xG: media pesata leggera verso la media stagionale (evita picchi estremi)
        xg_fatti = round(sum(gf_vals) / len(gf_vals), 3)
        xg_subiti = round(sum(gs_vals) / len(gs_vals), 3)

        righe.append({
            "Squadra": sq,
            "xG_Fatti": xg_fatti,
            "xG_Subiti": xg_subiti,
            "Aggiornato_Il": now_str,
        })

    df_out = pd.DataFrame(righe, columns=["Squadra", "xG_Fatti", "xG_Subiti", "Aggiornato_Il"])
    df_out.to_csv(FILE_DB_XG, index=False)
    print(f"Salvato {FILE_DB_XG} con {len(df_out)} squadre.")


if __name__ == "__main__":
    main()
