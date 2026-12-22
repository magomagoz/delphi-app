import json
import math
import os
import pandas as pd
from scipy.stats import pearsonr

FILE_DB_CALCIO = "database_pro_stagione_in_corso.csv"
FILE_DB_XG = "xg_cache_stagione.csv"
XG_REQUEST_TIMEOUT = 4.0

LEAGUE_MAP = {
    "SA": "Serie A",
    "PL": "Premier League",
    "ELC": "Championship",
    "PD": "La Liga",
    "BL1": "Bundesliga",
    "FL1": "Ligue 1",
    "CL": "UEFA Champions League",
    "PPL": "Primeira Liga",
    "DED": "Eredivisie",
    "BSA": "Serie A Brasile",
}

LEGHE_EUROPEE = ["SA", "PL", "ELC", "PD", "BL1", "FL1", "CL", "PPL", "DED"]
CAMP_GOLD = ["BL1", "SA", "PD", "ELC", "FL1", "PPL"]

COLONNE_MINUTI_GOL = [
    "Squadra",
    "Partite_Analizzate",
    "Gol_Fatti_1T",
    "Gol_Fatti_2T",
    "Perc_1T",
    "Perc_2T",
    "Media_MPG",
    "Media_MUG",
]

MAPPA_UNDERSTAT = {
    # --- SERIE A ---
    "Milan": "AC_Milan", "Inter": "Inter", "Roma": "Roma",
    "Lazio": "Lazio", "Juventus": "Juventus", "Napoli": "Napoli",
    "Atalanta": "Atalanta", "Bologna": "Bologna", "Fiorentina": "Fiorentina",
    "Genoa": "Genoa", "Torino": "Torino", "Sassuolo": "Sassuolo",
    "Verona": "Verona", "Empoli": "Empoli", "Lecce": "Lecce",
    "Udinese": "Udinese", "Cagliari": "Cagliari", "Frosinone": "Frosinone",
    "Salernitana": "Salernitana", "Monza": "Monza", "Como": "Como",
    "Parma": "Parma", "Venezia": "Venezia",
    "Internazionale": "Inter", "FC Internazionale Milano": "Inter",
    "Hellas Verona": "Verona", "Parma Calcio 1913": "Parma", "Como 1907": "Como",

    # --- PREMIER LEAGUE ---
    "Man City": "Manchester_City", "Manchester City": "Manchester_City",
    "Man United": "Manchester_United", "Manchester United": "Manchester_United",
    "Man Utd": "Manchester_United",
    "Newcastle": "Newcastle_United", "Newcastle United": "Newcastle_United",
    "Tottenham": "Tottenham", "Spurs": "Tottenham",
    "Arsenal": "Arsenal", "Chelsea": "Chelsea", "Liverpool": "Liverpool",
    "Aston Villa": "Aston_Villa", "West Ham": "West_Ham", "West Ham United": "West_Ham",
    "Brighton": "Brighton", "Brighton & Hove Albion": "Brighton",
    "Wolves": "Wolverhampton_Wanderers", "Wolverhampton": "Wolverhampton_Wanderers",
    "Nott'm Forest": "Nottingham_Forest", "Nottingham": "Nottingham_Forest",
    "Nottingham Forest": "Nottingham_Forest",
    "Crystal Palace": "Crystal_Palace", "Everton": "Everton",
    "Brentford": "Brentford", "Fulham": "Fulham", "Bournemouth": "Bournemouth",
    "Luton": "Luton", "Burnley": "Burnley", "Sheffield Utd": "Sheffield_United",
    "Leicester": "Leicester", "Leicester City": "Leicester",
    "Ipswich": "Ipswich", "Ipswich Town": "Ipswich", "Southampton": "Southampton",

    # --- LA LIGA ---
    "Real Madrid": "Real_Madrid", "Barcelona": "Barcelona", "FC Barcelona": "Barcelona", "Barça": "Barcelona",
    "Atletico": "Atletico_Madrid", "Atletico Madrid": "Atletico_Madrid", "Atleti": "Atletico_Madrid",
    "Atlético": "Atletico_Madrid", "Atlético Madrid": "Atletico_Madrid", "Atletico de Madrid": "Atletico_Madrid",
    "Girona": "Girona", "Athletic Bilbao": "Athletic_Club", "Athletic": "Athletic_Club",
    "Real Sociedad": "Real_Sociedad", "Sociedad": "Real_Sociedad",
    "Betis": "Real_Betis", "Real Betis": "Real_Betis",
    "Valencia": "Valencia", "Villarreal": "Villarreal",
    "Getafe": "Getafe", "Osasuna": "Osasuna", "Sevilla": "Sevilla",
    "Alaves": "Alaves", "Alavés": "Alaves", "Deportivo Alavés": "Alaves",
    "Las Palmas": "Las_Palmas", "UD Las Palmas": "Las_Palmas",
    "Rayo Vallecano": "Rayo_Vallecano", "Rayo": "Rayo_Vallecano",
    "Mallorca": "Mallorca", "RCD Mallorca": "Mallorca",
    "Celta Vigo": "Celta_Vigo", "Celta": "Celta_Vigo", "RC Celta de Vigo": "Celta_Vigo",
    "Cadiz": "Cadiz", "Almeria": "Almeria", "Granada": "Granada",
    "Valladolid": "Valladolid", "Real Valladolid": "Valladolid",
    "Leganes": "Leganes", "Leganés": "Leganes", "CD Leganés": "Leganes",
    "Espanyol": "Espanyol", "RCD Espanyol": "Espanyol", "Sporting Gijón": "Sporting_Gijon",

    # --- BUNDESLIGA ---
    "Bayern Munich": "Bayern_Munich", "Bayern": "Bayern_Munich", "FC Bayern": "Bayern_Munich", "FC Bayern München": "Bayern_Munich",
    "Dortmund": "Borussia_Dortmund", "Borussia Dortmund": "Borussia_Dortmund",
    "Leverkusen": "Bayer_Leverkusen", "Bayer Leverkusen": "Bayer_Leverkusen",
    "RB Leipzig": "RB_Leipzig", "Leipzig": "RB_Leipzig",
    "Stuttgart": "Stuttgart", "VfB Stuttgart": "Stuttgart",
    "Eintracht Frankfurt": "Eintracht_Frankfurt", "Frankfurt": "Eintracht_Frankfurt",
    "Freiburg": "Freiburg", "Hoffenheim": "Hoffenheim", "TSG 1899 Hoffenheim": "Hoffenheim",
    "Heidenheim": "Heidenheim", "1. FC Heidenheim 1846": "Heidenheim",
    "Werder Bremen": "Werder_Bremen", "Werder": "Werder_Bremen", "SV Werder Bremen": "Werder_Bremen",
    "Augsburg": "Augsburg", "Wolfsburg": "Wolfsburg", "VfL Wolfsburg": "Wolfsburg",
    "Mainz": "Mainz_05", "Mainz 05": "Mainz_05", "1. FSV Mainz 05": "Mainz_05",
    "M'gladbach": "Borussia_M.Gladbach", "Gladbach": "Borussia_M.Gladbach",
    "Borussia Monchengladbach": "Borussia_M.Gladbach", "Borussia M'gladbach": "Borussia_M.Gladbach",
    "Union Berlin": "Union_Berlin", "Bochum": "Bochum", "VfL Bochum 1848": "Bochum",
    "Koln": "FC_Cologne", "Cologne": "FC_Cologne", "Köln": "FC_Cologne", "1. FC Köln": "FC_Cologne",
    "Darmstadt": "Darmstadt", "St. Pauli": "St_Pauli", "FC St. Pauli": "St_Pauli",
    "Kiel": "Holstein_Kiel", "Holstein Kiel": "Holstein_Kiel",

    # --- LIGUE 1 ---
    "PSG": "Paris_Saint_Germain", "Paris SG": "Paris_Saint_Germain", "Paris Saint-Germain": "Paris_Saint_Germain",
    "Monaco": "Monaco", "AS Monaco": "Monaco",
    "Brest": "Brest", "Stade Brestois": "Brest",
    "Lille": "Lille", "Nice": "Nice", "Lens": "Lens",
    "Lyon": "Lyon", "Olympique Lyonnais": "Lyon",
    "Marseille": "Marseille", "Olympique de Marseille": "Marseille",
    "Rennes": "Rennes", "Toulouse": "Toulouse", "Reims": "Reims",
    "Montpellier": "Montpellier", "Strasbourg": "Strasbourg", "Nantes": "Nantes",
    "Le Havre": "Le_Havre", "Havre": "Le_Havre", "Lorient": "Lorient", "Metz": "Metz",
    "Clermont": "Clermont_Foot", "Auxerre": "Auxerre", "Angers": "Angers", "Saint-Etienne": "Saint-Etienne",

    # --- EXTRA ---
    "Feyenoord": "Feyenoord", "FC Twente": "Twente", "PSV Eindhoven": "PSV_Eindhoven",
    "Sporting CP": "Sporting_CP", "FC Porto": "Porto", "Deportivo La Coruna": "Deportivo",
}


def normalizza_chiave_squadra(nome_squadra):
    if not nome_squadra:
        return ""
    s = str(nome_squadra).strip()
    return MAPPA_UNDERSTAT.get(s, s).replace("_", " ").lower()


def carica_mappa_xg_locale(file_path=FILE_DB_XG):
    if not file_path or not os.path.exists(file_path):
        return {}
    try:
        df_xg = pd.read_csv(file_path)
    except Exception:
        return {}

    col_team = next((c for c in ["Squadra", "Team", "squadra", "team"] if c in df_xg.columns), None)
    col_gf = next((c for c in ["xG_Fatti", "xGF", "xg_fatti", "xgf"] if c in df_xg.columns), None)
    col_ga = next((c for c in ["xG_Subiti", "xGA", "xg_subiti", "xga"] if c in df_xg.columns), None)
    if not (col_team and col_gf and col_ga):
        return {}

    mappa = {}
    for _, r in df_xg.iterrows():
        key = normalizza_chiave_squadra(r[col_team])
        gf = pd.to_numeric(r[col_gf], errors="coerce")
        ga = pd.to_numeric(r[col_ga], errors="coerce")
        if key and pd.notnull(gf) and pd.notnull(ga):
            mappa[key] = (float(gf), float(ga))
    return mappa


def ottieni_xg_core(nome_squadra, mem_cache=None, xg_path=FILE_DB_XG):
    if not nome_squadra:
        return None, None
    key = normalizza_chiave_squadra(nome_squadra)
    if mem_cache is not None and key in mem_cache:
        return mem_cache[key]
    mappa = carica_mappa_xg_locale(xg_path)
    val = mappa.get(key, (None, None))
    if mem_cache is not None:
        mem_cache[key] = val
    return val


def costruisci_minuti_df_core(df_giocate, squadre):
    if df_giocate is None or df_giocate.empty or not squadre:
        return pd.DataFrame(columns=COLONNE_MINUTI_GOL)

    righe = []
    for sq in sorted(set(squadre)):
        sub = df_giocate[(df_giocate["HomeTeam"] == sq) | (df_giocate["AwayTeam"] == sq)].tail(15)
        n_match = len(sub)
        if n_match == 0:
            continue

        gol_1t = 0.0
        gol_2t = 0.0
        tot_gol = 0.0

        for _, r in sub.iterrows():
            is_h = r["HomeTeam"] == sq
            ft_val = r.get("FTHG") if is_h else r.get("FTAG")
            ht_val = r.get("HTHG") if is_h else r.get("HTAG")

            ft = float(ft_val) if pd.notnull(ft_val) else 0.0
            tot_gol += ft

            if pd.notnull(ht_val):
                ht = float(ht_val)
                gol_1t += ht
                gol_2t += max(0.0, ft - ht)
            else:
                gol_1t += ft * 0.45
                gol_2t += ft * 0.55

        tot_tempi = gol_1t + gol_2t
        perc_1t = round((gol_1t / tot_tempi) * 100.0, 1) if tot_tempi > 0 else 45.0
        perc_2t = round(100.0 - perc_1t, 1) if tot_tempi > 0 else 55.0

        media_gol_match = tot_gol / n_match
        ratio_1t = perc_1t / 100.0
        media_mpg = round(max(12.0, min(48.0, 34.0 - (ratio_1t - 0.45) * 28.0 - min(6.0, media_gol_match * 1.8))), 1)
        media_mug = round(max(55.0, min(88.0, 74.0 + (1.0 - ratio_1t - 0.55) * 24.0 + min(5.0, media_gol_match * 1.5))), 1)

        righe.append({
            "Squadra": sq,
            "Partite_Analizzate": n_match,
            "Gol_Fatti_1T": int(round(gol_1t)),
            "Gol_Fatti_2T": int(round(gol_2t)),
            "Perc_1T": perc_1t,
            "Perc_2T": perc_2t,
            "Media_MPG": media_mpg,
            "Media_MUG": media_mug,
        })

    return pd.DataFrame(righe, columns=COLONNE_MINUTI_GOL)


def applica_filtro_gaussiano(valori, sigma):
    if not valori:
        return 1.2
    n = len(valori)
    pesi = [math.exp(-(((n - 1) - i) ** 2) / (2 * (sigma ** 2))) for i in range(n)]
    return sum(v * p for v, p in zip(valori, pesi)) / sum(pesi)


def stima_quota(prob, aggio=0.0):
    if prob <= 0.001:
        return 99.00
    return round(1 / (prob * (1.0 + aggio)), 2)


def poisson_probability(actual, average):
    if average <= 0:
        average = 0.01
    return (math.pow(average, actual) * math.exp(-average)) / math.factorial(actual)


def analizza_severita_arbitro(df, nome_arbitro):
    if not nome_arbitro or nome_arbitro == "N.D." or df.empty:
        return 1.0
    try:
        partite = df[df["Referee"].str.contains(str(nome_arbitro), na=False, case=False)]
        if len(partite) < 3:
            return 1.0
        media_tot = (df["FTHG"] + df["FTAG"]).mean()
        media_arb = (partite["FTHG"] + partite["FTAG"]).mean()
        if pd.isna(media_arb) or pd.isna(media_tot):
            return 1.0
        return round(max(0.8, min(1.3, media_tot / media_arb)), 2)
    except Exception:
        return 1.0


def controlla_fatica(df, squadra, data_match_str):
    try:
        data_m = pd.to_datetime(data_match_str, dayfirst=True).normalize()
        storico = df[
            (df["Status"] == "FINISHED")
            & ((df["HomeTeam"] == squadra) | (df["AwayTeam"] == squadra))
        ].copy()
        if storico.empty:
            return False
        storico["Date_dt"] = pd.to_datetime(storico["Date"], utc=True).dt.tz_localize(None).dt.normalize()
        ultima_partita = storico[storico["Date_dt"] < data_m]["Date_dt"].max()
        if pd.notnull(ultima_partita):
            return (data_m - ultima_partita).days <= 3
    except Exception:
        pass
    return False


def calcola_late_goal_index(casa, fuori):
    val = (len(str(casa)) + len(str(fuori))) % 10
    return round(val * 0.10 + 0.5, 2)


def calcola_criterio_kelly(prob_modello, quota_bookmaker, frazione=0.30):
    if quota_bookmaker <= 1.0 or prob_modello <= 0:
        return 0.0
    b = quota_bookmaker - 1.0
    q = 1.0 - prob_modello
    kelly_fraction = (b * prob_modello - q) / b
    if kelly_fraction <= 0:
        return 0.0
    return round(kelly_fraction * frazione * 100, 2)


def analizza_pericolosita_tempi(df_giocate, squadra):
    ultime = df_giocate[(df_giocate["HomeTeam"] == squadra) | (df_giocate["AwayTeam"] == squadra)].tail(15)
    gol_fatti_1t = gol_fatti_2t = match_validi = 0

    for _, r in ultime.iterrows():
        is_home = r["HomeTeam"] == squadra
        f_tot = r["FTHG"] if is_home else r["FTAG"]
        h_1t = r.get("HTHG") if is_home else r.get("HTAG")
        if pd.notnull(h_1t):
            gol_fatti_1t += h_1t
            gol_fatti_2t += (f_tot - h_1t)
            match_validi += 1

    if match_validi == 0:
        return 0.0, 0.0
    tot = gol_fatti_1t + gol_fatti_2t
    if tot == 0:
        return 0.0, 0.0
    perc_1t = round((gol_fatti_1t / tot * 100), 1)
    perc_2t = round(100.0 - perc_1t, 1)
    return perc_1t, perc_2t


def analizza_h2h(df_giocate, casa, fuori):
    storico = df_giocate[
        ((df_giocate["HomeTeam"] == casa) & (df_giocate["AwayTeam"] == fuori))
        | ((df_giocate["HomeTeam"] == fuori) & (df_giocate["AwayTeam"] == casa))
    ].tail(5)
    if storico.empty:
        return 1.0, 1.0, "Nessun precedente recente"

    punti_casa = 0
    for _, r in storico.iterrows():
        if r["HomeTeam"] == casa:
            if r["FTHG"] > r["FTAG"]:
                punti_casa += 3
            elif r["FTHG"] == r["FTAG"]:
                punti_casa += 1
        else:
            if r["FTAG"] > r["FTHG"]:
                punti_casa += 3
            elif r["FTAG"] == r["FTHG"]:
                punti_casa += 1

    win_rate = punti_casa / (len(storico) * 3)
    bonus_h2h_casa = round(0.9 + (win_rate * 0.2), 2)
    bonus_h2h_fuori = round(2.0 - bonus_h2h_casa, 2)
    return bonus_h2h_casa, bonus_h2h_fuori, f"Ultimi {len(storico)} match: {punti_casa} pt fatti dal team casa"


def get_stats(team, is_home_side, df_giocate):
    if "Date" in df_giocate.columns:
        df_giocate = df_giocate.copy()
        df_giocate["Date"] = pd.to_datetime(df_giocate["Date"], utc=True, errors="coerce")
        df_giocate = df_giocate.sort_values("Date")
    t = df_giocate[(df_giocate["HomeTeam"] == team) | (df_giocate["AwayTeam"] == team)].tail(15)
    if t.empty:
        return 1.2, 1.2

    gf_list = t.apply(lambda r: r["FTHG"] if r["HomeTeam"] == team else r["FTAG"], axis=1).tolist()
    gs_list = t.apply(lambda r: r["FTAG"] if r["HomeTeam"] == team else r["FTHG"], axis=1).tolist()
    gf_all = applica_filtro_gaussiano(gf_list, sigma=5.0)
    gs_all = applica_filtro_gaussiano(gs_list, sigma=5.0)

    stats_cond = t[t["HomeTeam"] == team] if is_home_side else t[t["AwayTeam"] == team]
    if not stats_cond.empty and len(stats_cond) >= 3:
        gf_cond = applica_filtro_gaussiano((stats_cond["FTHG"] if is_home_side else stats_cond["FTAG"]).tolist(), sigma=3.0)
        gs_cond = applica_filtro_gaussiano((stats_cond["FTAG"] if is_home_side else stats_cond["FTHG"]).tolist(), sigma=3.0)
        gf = (gf_cond * 0.7) + (gf_all * 0.3)
        gs = (gs_cond * 0.7) + (gs_all * 0.3)
    else:
        gf, gs = gf_all, gs_all
    return max(0.5, gf), max(0.5, gs)


def get_avg_goals_lega(giocate_df, codice_lega, fallback_df=None):
    base_df = fallback_df if fallback_df is not None else giocate_df
    sub = giocate_df[giocate_df["League"] == codice_lega]
    src = sub if len(sub) >= 20 else base_df
    val = pd.to_numeric(src["FTHG"], errors="coerce").mean()
    return max(1.1, float(val)) if pd.notnull(val) else 1.5


def calcola_trend_forma(df_giocate, squadra):
    ultime = df_giocate[(df_giocate["HomeTeam"] == squadra) | (df_giocate["AwayTeam"] == squadra)].tail(4)
    if ultime.empty:
        return "N.D.", 1.0
    punti = 0
    stringa_trend = []
    for _, r in ultime.iterrows():
        is_home = r["HomeTeam"] == squadra
        gf = r["FTHG"] if is_home else r["FTAG"]
        gs = r["FTAG"] if is_home else r["FTHG"]
        if gf > gs:
            punti += 3
            stringa_trend.append("🟢")
        elif gf == gs:
            punti += 1
            stringa_trend.append("🟡")
        else:
            stringa_trend.append("🔴")
    return "".join(stringa_trend), round(0.92 + (punti / 12) * 0.16, 2)


def calcola_rho_dinamico(team_home, team_away, df_giocate):
    try:
        match_storici = df_giocate[(df_giocate["HomeTeam"] == team_home) & (df_giocate["AwayTeam"] == team_away)]
        if len(match_storici) >= 5:
            corr, _ = pearsonr(match_storici["FTHG"], match_storici["FTAG"])
            return max(-0.25, min(0.0, -abs(corr) * 0.3))
    except Exception:
        pass
    return -0.15


def calcola_tasso_zero_zero(df_giocate, squadra):
    storico = df_giocate[(df_giocate["HomeTeam"] == squadra) | (df_giocate["AwayTeam"] == squadra)]
    if len(storico) < 5:
        return 0.0
    zeri = len(storico[(storico["FTHG"] == 0) & (storico["FTAG"] == 0)])
    return round(zeri / len(storico), 2)


def calcola_mpg_mug_da_db(
    casa, fuori, exp_h, exp_a,
    dist_1t_h=50.0, dist_2t_h=50.0, dist_1t_a=50.0, dist_2t_a=50.0,
    fatica=False, df_minuti=None
):
    fasce = [(0, 15), (15, 30), (30, 45), (45, 60), (60, 75), (75, 90)]
    labels = [f"{a+1}-{b}'" for a, b in fasce]

    lam_tot = max(0.05, float(exp_h) + float(exp_a))
    p_no_gol = math.exp(-lam_tot)

    w_1t_h = float(dist_1t_h) if float(dist_1t_h) > 0 else 45.0
    w_1t_a = float(dist_1t_a) if float(dist_1t_a) > 0 else 45.0
    w_2t_h = float(dist_2t_h) if float(dist_2t_h) > 0 else 55.0
    w_2t_a = float(dist_2t_a) if float(dist_2t_a) > 0 else 55.0

    medie_mpg, medie_mug = [], []
    ha_dati_reali = False

    if df_minuti is not None and not df_minuti.empty:
        for sq in [casa, fuori]:
            row = df_minuti[df_minuti["Squadra"].astype(str).str.lower() == str(sq).lower()]
            if not row.empty:
                r = row.iloc[0]
                ha_dati_reali = True
                if pd.notnull(r.get("Media_MPG")):
                    medie_mpg.append(float(r["Media_MPG"]))
                if pd.notnull(r.get("Media_MUG")):
                    medie_mug.append(float(r["Media_MUG"]))

    quota_1t = ((w_1t_h + w_1t_a) / 200.0)
    if medie_mpg:
        quota_1t += (30.0 - (sum(medie_mpg) / len(medie_mpg))) * 0.006
    quota_1t = max(0.25, min(0.68, quota_1t))

    pesi_mpg_1t = [0.28, 0.36, 0.36]
    pesi_mpg_2t = [0.45, 0.35, 0.20]
    pesi_mpg = [p * quota_1t for p in pesi_mpg_1t] + [p * (1.0 - quota_1t) for p in pesi_mpg_2t]
    som_mpg = sum(pesi_mpg)
    mpg_probs = {lbl: (pesi_mpg[i] / som_mpg) * (1.0 - p_no_gol) for i, lbl in enumerate(labels)}

    quota_2t = ((w_2t_h + w_2t_a) / 200.0)
    if medie_mug:
        quota_2t += ((sum(medie_mug) / len(medie_mug)) - 74.0) * 0.006
    quota_2t = max(0.35, min(0.80, quota_2t))

    fatica_boost = 1.15 if fatica else 1.0
    pesi_mug_1t = [0.12, 0.28, 0.60]
    pesi_mug_2t = [0.12, 0.23, 0.65 * fatica_boost]
    pesi_mug = [p * (1.0 - quota_2t) for p in pesi_mug_1t] + [p * quota_2t for p in pesi_mug_2t]
    som_mug = sum(pesi_mug)
    mug_probs = {lbl: (pesi_mug[i] / som_mug) * (1.0 - p_no_gol) for i, lbl in enumerate(labels)}

    top_mpg = sorted(mpg_probs.items(), key=lambda x: x[1], reverse=True)[:2]
    top_mug = sorted(mug_probs.items(), key=lambda x: x[1], reverse=True)[:2]

    return {
        "mpg_top2": ", ".join([f"{k} (Q: {stima_quota(v):.2f})" for k, v in top_mpg]),
        "mug_top2": ", ".join([f"{k} (Q: {stima_quota(v):.2f})" for k, v in top_mug]),
        "mpg_top3": ", ".join([f"{k} (Q: {stima_quota(v):.2f})" for k, v in top_mpg]),
        "mug_top3": ", ".join([f"{k} (Q: {stima_quota(v):.2f})" for k, v in top_mug]),
        "mpg_raw": mpg_probs,
        "mug_raw": mug_probs,
        "fonte_minuti": "Modello Tempi (Memoria)" if ha_dati_reali else "Modello Tempi (Base)",
        "media_mpg_str": f"{sum(medie_mpg)/len(medie_mpg):.1f}'" if medie_mpg else "N.D.",
        "media_mug_str": f"{sum(medie_mug)/len(medie_mug):.1f}'" if medie_mug else "N.D.",
    }


def scansiona_segnali_gold(
    giorni_anticipo=3,
    soglia_fiducia=0.85,
    db_path=FILE_DB_CALCIO,
    xg_path=FILE_DB_XG,
):
    if not os.path.exists(db_path):
        return []

    df = pd.read_csv(db_path)
    if df.empty or "League" not in df.columns:
        return []

    df["Date"] = pd.to_datetime(df["Date"], utc=True, errors="coerce")
    today = pd.Timestamp.now(tz="UTC").normalize()
    limite_futuro = today + pd.Timedelta(days=giorni_anticipo)

    matches_target = df[
        (df["League"].isin(CAMP_GOLD))
        & (df["Status"].isin(["TIMED", "SCHEDULED"]))
        & (df["Date"].dt.normalize() >= today)
        & (df["Date"].dt.normalize() <= limite_futuro)
    ]
    if matches_target.empty:
        return []

    giocate = df[df["Status"] == "FINISHED"].copy()
    squadre_radar = sorted(set(matches_target["HomeTeam"].dropna()).union(set(matches_target["AwayTeam"].dropna())))
    df_minuti = costruisci_minuti_df_core(giocate, squadre_radar)
    mem_xg = {}
    segnali = []

    for _, m in matches_target.iterrows():
        casa, fuori = m["HomeTeam"], m["AwayTeam"]
        nome_lega_radar = LEAGUE_MAP.get(m["League"], m["League"])
        avg_g = get_avg_goals_lega(giocate, m["League"], fallback_df=giocate)

        att_h, dif_h = get_stats(casa, True, giocate)
        att_a, dif_a = get_stats(fuori, False, giocate)

        xg_h, xg_a = ottieni_xg_core(casa, mem_xg, xg_path), ottieni_xg_core(fuori, mem_xg, xg_path)
        if xg_h[0] is not None and xg_h[1] is not None and xg_a[0] is not None and xg_a[1] is not None:
            att_h = (att_h * 0.4) + (xg_h[0] * 0.6)
            dif_h = (dif_h * 0.4) + (xg_h[1] * 0.6)
            att_a = (att_a * 0.4) + (xg_a[0] * 0.6)
            dif_a = (dif_a * 0.4) + (xg_a[1] * 0.6)

        _, molt_h = calcola_trend_forma(giocate, casa)
        _, molt_a = calcola_trend_forma(giocate, fuori)
        m_h2h_h, m_h2h_a, _ = analizza_h2h(giocate, casa, fuori)
        molt_arb = analizza_severita_arbitro(giocate, str(m.get("Referee", "N.D.")))

        exp_h = (att_h * dif_a / avg_g) * molt_h * (2 - molt_arb) * m_h2h_h
        exp_a = (att_a * dif_h / avg_g) * molt_a * (2 - molt_arb) * m_h2h_a

        p1 = px = p2 = tot = 0.0
        re_fin_grezzi = []
        rho = calcola_rho_dinamico(casa, fuori, giocate)

        data_ora_ita = m["Date"].tz_convert("Europe/Rome")
        mese_match = data_ora_ita.month
        penalita_fine_stagione = 0.05 if (
            (nome_lega_radar == "Serie A Brasile" and mese_match in [11, 12])
            or (nome_lega_radar != "Serie A Brasile" and mese_match in [4, 5])
        ) else 0.0

        for i in range(6):
            for j in range(6):
                prob = poisson_probability(i, exp_h) * poisson_probability(j, exp_a)
                if i == 0 and j == 0:
                    prob *= max(0, 1 - exp_h * exp_a * rho)
                elif i == 0 and j == 1:
                    prob *= max(0, 1 + exp_h * rho)
                elif i == 1 and j == 0:
                    prob *= max(0, 1 + exp_a * rho)
                elif i == 1 and j == 1:
                    prob *= max(0, 1 - rho)
                tot += prob
                if i > j:
                    p1 += prob
                elif i == j:
                    px += prob
                else:
                    p2 += prob
                re_fin_grezzi.append({"s": f"{i}-{j}", "p": prob})

        if tot > 0:
            p1 /= tot
            px /= tot
            p2 /= tot
            re_fin = [{"s": item["s"], "p": item["p"] / tot} for item in re_fin_grezzi]
        else:
            re_fin = re_fin_grezzi

        fiducia_max = max(p1, px, p2) - penalita_fine_stagione
        if fiducia_max >= soglia_fiducia:
            top_6_re = sorted(re_fin, key=lambda x: x["p"], reverse=True)[:6]
            stringa_re = ", ".join([f"{v['s']} (Q: {stima_quota(v['p']):.2f})" for v in top_6_re])

            d_1t_h, d_2t_h = analizza_pericolosita_tempi(giocate, casa)
            d_1t_a, d_2t_a = analizza_pericolosita_tempi(giocate, fuori)
            fatica_r = controlla_fatica(df, casa, data_ora_ita.strftime("%d/%m/%Y")) or controlla_fatica(
                df, fuori, data_ora_ita.strftime("%d/%m/%Y")
            )
            mpg_mug_r = calcola_mpg_mug_da_db(
                casa, fuori, exp_h, exp_a,
                d_1t_h, d_2t_h, d_1t_a, d_2t_a,
                fatica=fatica_r,
                df_minuti=df_minuti,
            )

            segnali.append({
                "Data": data_ora_ita.strftime("%d/%m"),
                "Ora": data_ora_ita.strftime("%H:%M"),
                "Lega": nome_lega_radar,
                "Partita": f"{casa} vs {fuori}",
                "Fiducia": f"{int(fiducia_max * 100)}%",
                "Top 2 MPG": mpg_mug_r["mpg_top2"],
                "Top 2 MUG": mpg_mug_r["mug_top2"],
                "Top 6 RE": stringa_re,
            })

    return sorted(segnali, key=lambda x: (x["Data"], x["Ora"]))


def estrai_top_10_europa(giorni_anticipo=5, top_n=15, db_path=FILE_DB_CALCIO, xg_path=FILE_DB_XG):
    if not os.path.exists(db_path):
        return []

    df = pd.read_csv(db_path)
    if df.empty or "League" not in df.columns:
        return []

    df["Date"] = pd.to_datetime(df["Date"], utc=True, errors="coerce")
    today = pd.Timestamp.now(tz="UTC").normalize()
    limite = today + pd.Timedelta(days=giorni_anticipo)

    matches_eu = df[
        (df["League"].isin(LEGHE_EUROPEE))
        & (df["Status"].isin(["TIMED", "SCHEDULED"]))
        & (df["Date"].dt.normalize() >= today)
        & (df["Date"].dt.normalize() <= limite)
    ].sort_values(by="Date")
    if matches_eu.empty:
        return []

    giocate = df[df["Status"] == "FINISHED"].copy()
    squadre_eu = sorted(set(matches_eu["HomeTeam"].dropna()).union(set(matches_eu["AwayTeam"].dropna())))
    df_minuti = costruisci_minuti_df_core(giocate, squadre_eu)
    mem_xg = {}
    migliori_per_squadra = {}

    for _, m in matches_eu.iterrows():
        casa, fuori = m["HomeTeam"], m["AwayTeam"]
        nome_lega = LEAGUE_MAP.get(m["League"], m["League"])
        dt_ita = m["Date"].tz_convert("Europe/Rome")

        att_h, dif_h = get_stats(casa, True, giocate)
        att_a, dif_a = get_stats(fuori, False, giocate)

        xg_h, xg_a = ottieni_xg_core(casa, mem_xg, xg_path), ottieni_xg_core(fuori, mem_xg, xg_path)
        if xg_h[0] is not None and xg_h[1] is not None and xg_a[0] is not None and xg_a[1] is not None:
            att_h = (att_h * 0.4) + (xg_h[0] * 0.6)
            dif_h = (dif_h * 0.4) + (xg_h[1] * 0.6)
            att_a = (att_a * 0.4) + (xg_a[0] * 0.6)
            dif_a = (dif_a * 0.4) + (xg_a[1] * 0.6)

        _, molt_h = calcola_trend_forma(giocate, casa)
        _, molt_a = calcola_trend_forma(giocate, fuori)
        m_h2h_h, m_h2h_a, _ = analizza_h2h(giocate, casa, fuori)
        molt_arb = analizza_severita_arbitro(giocate, str(m.get("Referee", "N.D.")))
        avg_g = get_avg_goals_lega(giocate, m["League"], fallback_df=giocate)

        exp_h = max(0.05, (att_h * dif_a / avg_g) * molt_h * (2 - molt_arb) * m_h2h_h)
        exp_a = max(0.05, (att_a * dif_h / avg_g) * molt_a * (2 - molt_arb) * m_h2h_a)
        rho = calcola_rho_dinamico(casa, fuori, giocate)
        zip_mult = 1.15 if (calcola_tasso_zero_zero(giocate, casa) >= 0.25 and calcola_tasso_zero_zero(giocate, fuori) >= 0.25) else 1.0

        p1 = px = p2 = pu = pg = tot = 0.0
        sgc = {i: 0.0 for i in range(6)}
        sgo = {i: 0.0 for i in range(6)}

        for i in range(6):
            for j in range(6):
                prob = poisson_probability(i, exp_h) * poisson_probability(j, exp_a)
                if i == 0 and j == 0:
                    prob *= max(0.0, 1.0 - exp_h * exp_a * rho) * zip_mult
                elif i == 0 and j == 1:
                    prob *= max(0.0, 1.0 + exp_h * rho)
                elif i == 1 and j == 0:
                    prob *= max(0.0, 1.0 + exp_a * rho)
                elif i == 1 and j == 1:
                    prob *= max(0.0, 1.0 - rho)
                tot += prob
                if i > j:
                    p1 += prob
                elif i == j:
                    px += prob
                else:
                    p2 += prob
                if i + j < 2.5:
                    pu += prob
                if i > 0 and j > 0:
                    pg += prob
                sgc[i] += prob
                sgo[j] += prob

        if tot <= 0:
            continue
        p1 /= tot; px /= tot; p2 /= tot; pu /= tot; pg /= tot
        p_over = max(0.0, 1.0 - pu)
        p_nogol = max(0.0, 1.0 - pg)
        for k in sgc:
            sgc[k] /= tot
        for k in sgo:
            sgo[k] /= tot

        p_sgc_gt2 = sum(v for k, v in sgc.items() if k > 2)
        p_sgo_gt2 = sum(v for k, v in sgo.items() if k > 2)

        d_1t_h, d_2t_h = analizza_pericolosita_tempi(giocate, casa)
        d_1t_a, d_2t_a = analizza_pericolosita_tempi(giocate, fuori)
        fatica_r = controlla_fatica(df, casa, dt_ita.strftime("%d/%m/%Y")) or controlla_fatica(
            df, fuori, dt_ita.strftime("%d/%m/%Y")
        )
        mpg_mug_r = calcola_mpg_mug_da_db(
            casa, fuori, exp_h, exp_a,
            d_1t_h, d_2t_h, d_1t_a, d_2t_a,
            fatica=fatica_r,
            df_minuti=df_minuti,
        )

        top_mpg_lbl, top_mpg_p = sorted(mpg_mug_r["mpg_raw"].items(), key=lambda x: x[1], reverse=True)[0]
        top_mug_lbl, top_mug_p = sorted(mpg_mug_r["mug_raw"].items(), key=lambda x: x[1], reverse=True)[0]

        candidati_casa = [
            (f"{casa} 1", p1), (f"{casa} Over 2.5", p_over), (f"{casa} Under 2.5", pu),
            (f"{casa} Gol", pg), (f"{casa} NoGol", p_nogol), (f"{casa} SGC > 2", p_sgc_gt2),
            (f"{casa} MPG {top_mpg_lbl}", top_mpg_p), (f"{casa} MUG {top_mug_lbl}", top_mug_p),
        ]
        candidati_fuori = [
            (f"{fuori} 2", p2), (f"{fuori} Over 2.5", p_over), (f"{fuori} Under 2.5", pu),
            (f"{fuori} Gol", pg), (f"{fuori} NoGol", p_nogol), (f"{fuori} SGO > 2", p_sgo_gt2),
            (f"{fuori} MPG {top_mpg_lbl}", top_mpg_p), (f"{fuori} MUG {top_mug_lbl}", top_mug_p),
        ]

        for sq, cands in [(casa, candidati_casa), (fuori, candidati_fuori)]:
            best_label, best_prob = max(cands, key=lambda item: item[1])
            record = {
                "Squadra": sq, "Pronostico": best_label, "Prob_Num": best_prob,
                "Probabilità": f"{best_prob:.1%}", "Quota Stimata": stima_quota(best_prob),
                "Partita": f"{casa} vs {fuori}", "Lega": nome_lega,
                "Data": dt_ita.strftime("%d/%m/%Y"), "Ora": dt_ita.strftime("%H:%M"),
            }
            if sq not in migliori_per_squadra or best_prob > migliori_per_squadra[sq]["Prob_Num"]:
                migliori_per_squadra[sq] = record

    ordinati = sorted(migliori_per_squadra.values(), key=lambda x: x["Prob_Num"], reverse=True)[:top_n]
    return [
        {
            "#": idx,
            "Squadra": item["Squadra"],
            "Pronostico": item["Pronostico"],
            "Probabilità": item["Probabilità"],
            "Quota Stimata": item["Quota Stimata"],
            "Partita": item["Partita"],
            "Lega": item["Lega"],
            "Data": item["Data"],
            "Ora": item["Ora"],
        }
        for idx, item in enumerate(ordinati, start=1)
    ]
