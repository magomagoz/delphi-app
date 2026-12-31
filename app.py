import streamlit as st
import pandas as pd
import math
import requests
import os
import time
import re
from datetime import datetime, date
import pytz
from fpdf import FPDF
from scipy.stats import pearsonr
import json
import hashlib
import tempfile
import altair as alt
import html

    
ROMA_TZ = pytz.timezone("Europe/Rome")


def now_roma_str(fmt="%Y-%m-%d %H:%M"):
    return datetime.now(ROMA_TZ).strftime(fmt)


def format_mtime_roma(file_path, fmt="%d/%m/%Y %H:%M"):
    ts = os.path.getmtime(file_path)
    dt_roma = datetime.fromtimestamp(ts, tz=pytz.UTC).astimezone(ROMA_TZ)
    return dt_roma.strftime(fmt)


MAPPA_UNDERSTAT = {
    # --- SERIE A ---
    'Milan': 'AC_Milan', 'Inter': 'Inter', 'Roma': 'Roma',
    'Lazio': 'Lazio', 'Juventus': 'Juventus', 'Napoli': 'Napoli',
    'Atalanta': 'Atalanta', 'Bologna': 'Bologna', 'Fiorentina': 'Fiorentina',
    'Genoa': 'Genoa', 'Torino': 'Torino', 'Sassuolo': 'Sassuolo',
    'Verona': 'Verona', 'Empoli': 'Empoli', 'Lecce': 'Lecce',
    'Udinese': 'Udinese', 'Cagliari': 'Cagliari', 'Frosinone': 'Frosinone',
    'Salernitana': 'Salernitana', 'Monza': 'Monza', 'Como': 'Como',
    'Parma': 'Parma', 'Venezia': 'Venezia', 'Internazionale': 'Inter', 'FC Internazionale Milano': 'Inter',
    'Hellas Verona': 'Verona', 'Parma Calcio 1913': 'Parma', 'Como 1907': 'Como',

    # --- PREMIER LEAGUE ---
    'Man City': 'Manchester_City', 'Manchester City': 'Manchester_City',
    'Man United': 'Manchester_United', 'Manchester United': 'Manchester_United',
    'Newcastle': 'Newcastle_United', 'Newcastle United': 'Newcastle_United',
    'Tottenham': 'Tottenham', 'Spurs': 'Tottenham',
    'Arsenal': 'Arsenal', 'Chelsea': 'Chelsea', 'Liverpool': 'Liverpool',
    'Aston Villa': 'Aston_Villa', 'West Ham': 'West_Ham', 'Brighton': 'Brighton',
    'Wolves': 'Wolverhampton_Wanderers', 'Wolverhampton': 'Wolverhampton_Wanderers',
    'Nott\'m Forest': 'Nottingham_Forest', 'Nottingham': 'Nottingham_Forest',
    'Crystal Palace': 'Crystal_Palace', 'Everton': 'Everton',
    'Brentford': 'Brentford', 'Fulham': 'Fulham', 'Bournemouth': 'Bournemouth',
    'Luton': 'Luton', 'Burnley': 'Burnley', 'Sheffield Utd': 'Sheffield_United',
    'Leicester': 'Leicester', 'Ipswich': 'Ipswich', 'Southampton': 'Southampton', 'Man Utd': 'Manchester_United',
    'Nottingham Forest': 'Nottingham_Forest', 'Brighton & Hove Albion': 'Brighton', 'West Ham United': 'West_Ham',
    'Leicester City': 'Leicester', 'Ipswich Town': 'Ipswich',

    # --- LA LIGA ---
    'Real Madrid': 'Real_Madrid', 'Barcelona': 'Barcelona',
    'Atletico': 'Atletico_Madrid', 'Atletico Madrid': 'Atletico_Madrid', 'Atleti': 'Atletico_Madrid',
    'Girona': 'Girona', 'Athletic Bilbao': 'Athletic_Club', 'Athletic': 'Athletic_Club',
    'Real Sociedad': 'Real_Sociedad', 'Sociedad': 'Real_Sociedad',
    'Betis': 'Real_Betis', 'Real Betis': 'Real_Betis',
    'Valencia': 'Valencia', 'Villarreal': 'Villarreal',
    'Getafe': 'Getafe', 'Osasuna': 'Osasuna', 'Sevilla': 'Sevilla',
    'Alaves': 'Alaves', 'Las Palmas': 'Las_Palmas',
    'Rayo Vallecano': 'Rayo_Vallecano', 'Rayo': 'Rayo_Vallecano',
    'Mallorca': 'Mallorca', 'Celta Vigo': 'Celta_Vigo', 'Celta': 'Celta_Vigo',
    'Cadiz': 'Cadiz', 'Almeria': 'Almeria', 'Granada': 'Granada',
    'Valladolid': 'Valladolid', 'Leganes': 'Leganes', 'Espanyol': 'Espanyol',
    'Atlético': 'Atletico_Madrid', 'Alavés': 'Alaves', 'Leganés': 'Leganes', 'Real Valladolid': 'Valladolid', 'Sporting Gijón': 'Sporting_Gijon',

    # --- BUNDESLIGA ---
    'Bayern Munich': 'Bayern_Munich', 'Bayern': 'Bayern_Munich',
    'Dortmund': 'Borussia_Dortmund', 'Borussia Dortmund': 'Borussia_Dortmund',
    'Leverkusen': 'Bayer_Leverkusen', 'Bayer Leverkusen': 'Bayer_Leverkusen',
    'RB Leipzig': 'RB_Leipzig', 'Leipzig': 'RB_Leipzig',
    'Stuttgart': 'Stuttgart', 'Eintracht Frankfurt': 'Eintracht_Frankfurt', 'Frankfurt': 'Eintracht_Frankfurt',
    'Freiburg': 'Freiburg', 'Hoffenheim': 'Hoffenheim',
    'Heidenheim': 'Heidenheim', 'Werder Bremen': 'Werder_Bremen', 'Werder': 'Werder_Bremen',
    'Augsburg': 'Augsburg', 'Wolfsburg': 'Wolfsburg',
    'Mainz': 'Mainz_05', 'Mainz 05': 'Mainz_05',
    'M\'gladbach': 'Borussia_M.Gladbach', 'Gladbach': 'Borussia_M.Gladbach', 'Borussia Monchengladbach': 'Borussia_M.Gladbach',
    'Union Berlin': 'Union_Berlin', 'Bochum': 'Bochum',
    'Koln': 'FC_Cologne', 'Cologne': 'FC_Cologne', 'Darmstadt': 'Darmstadt',
    'St. Pauli': 'St_Pauli', 'Kiel': 'Holstein_Kiel', 'FC Bayern': 'Bayern_Munich',
    'Borussia M\'gladbach': 'Borussia_M.Gladbach', 'Köln': 'FC_Cologne',

    # --- LIGUE 1 ---
    'PSG': 'Paris_Saint_Germain', 'Paris SG': 'Paris_Saint_Germain', 'Paris Saint-Germain': 'Paris_Saint_Germain',
    'Monaco': 'Monaco', 'Brest': 'Brest', 'Lille': 'Lille',
    'Nice': 'Nice', 'Lens': 'Lens', 'Lyon': 'Lyon',
    'Marseille': 'Marseille', 'Rennes': 'Rennes',
    'Toulouse': 'Toulouse', 'Reims': 'Reims',
    'Montpellier': 'Montpellier', 'Strasbourg': 'Strasbourg',
    'Nantes': 'Nantes', 'Le Havre': 'Le_Havre', 'Havre': 'Le_Havre',
    'Lorient': 'Lorient', 'Metz': 'Metz', 'Clermont': 'Clermont_Foot',
    'Auxerre': 'Auxerre', 'Angers': 'Angers', 'Saint-Etienne': 'Saint-Etienne',
    'Olympique Lyonnais': 'Lyon', 'Olympique de Marseille': 'Marseille',
    'AS Monaco': 'Monaco', 'Stade Brestois': 'Brest',

    # Varianti extra comuni da API / report
    'AC Milan': 'AC_Milan',
    'FC Barcelona': 'Barcelona',
    'Barça': 'Barcelona',
    'Atlético Madrid': 'Atletico_Madrid',
    'Atletico de Madrid': 'Atletico_Madrid',
    'FC Bayern München': 'Bayern_Munich',
    '1. FC Köln': 'FC_Cologne',
    '1. FC Heidenheim 1846': 'Heidenheim',
    'SV Werder Bremen': 'Werder_Bremen',
    'VfB Stuttgart': 'Stuttgart',
    'VfL Wolfsburg': 'Wolfsburg',
    'VfL Bochum 1848': 'Bochum',
    'TSG 1899 Hoffenheim': 'Hoffenheim',
    '1. FSV Mainz 05': 'Mainz_05',
    'FC St. Pauli': 'St_Pauli',
    'Holstein Kiel': 'Holstein_Kiel',
    'RCD Mallorca': 'Mallorca',
    'RC Celta de Vigo': 'Celta_Vigo',
    'RCD Espanyol': 'Espanyol',
    'Deportivo Alavés': 'Alaves',
    'CD Leganés': 'Leganes',
    'UD Las Palmas': 'Las_Palmas',
    'Feyenoord': 'Feyenoord',
    'FC Twente': 'Twente',
    'PSV Eindhoven': 'PSV_Eindhoven',
    'Sporting CP': 'Sporting_CP',
    'FC Porto': 'Porto',
    'Deportivo La Coruna': 'Deportivo',
}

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

FASCE_1T = {"1-15'", "16-30'", "31-45'"}
FASCE_2T = {"46-60'", "61-75'", "76-90'"}

FILE_DB_XG = "xg_cache_stagione.csv"
XG_REQUEST_TIMEOUT = 4.0
API_TOKEN = 'c7a609a0580f4200add2751d787b3c68'
FILE_DB_CALCIO = 'database_pro_stagione_in_corso.csv'
FILE_DB_PRONOSTICI = 'database_pronostici.csv'


def _normalizza_chiave_squadra(nome_squadra):
    if not nome_squadra:
        return ""
    s = str(nome_squadra).strip()
    return MAPPA_UNDERSTAT.get(s, s).replace("_", " ").lower()


def _get_xg_config():
    feed_url = os.environ.get("XG_FEED_URL", "").strip()
    api_key = os.environ.get("XG_API_KEY", "").strip()
    try:
        if not feed_url and "XG_FEED_URL" in st.secrets:
            feed_url = str(st.secrets["XG_FEED_URL"]).strip()
        if not api_key and "XG_API_KEY" in st.secrets:
            api_key = str(st.secrets["XG_API_KEY"]).strip()
    except Exception:
        pass
    return feed_url, api_key


def _normalizza_df_xg(df_xg):
    if df_xg is None or not isinstance(df_xg, pd.DataFrame) or df_xg.empty:
        return pd.DataFrame(columns=["Squadra", "xG_Fatti", "xG_Subiti", "Aggiornato_Il"])

    df_norm = df_xg.copy().dropna(axis=1, how="all")
    df_norm.columns = [str(c).strip() for c in df_norm.columns]

    rename_map = {}
    for c in df_norm.columns:
        low = c.lower()
        if low in ("squadra", "team", "club"):
            rename_map[c] = "Squadra"
        elif low in ("xg_fatti", "xgf", "xg for", "xg_for"):
            rename_map[c] = "xG_Fatti"
        elif low in ("xg_subiti", "xga", "xg against", "xg_against"):
            rename_map[c] = "xG_Subiti"
        elif low in ("aggiornato_il", "updated_at"):
            rename_map[c] = "Aggiornato_Il"
    df_norm = df_norm.rename(columns=rename_map)

    if not {"Squadra", "xG_Fatti", "xG_Subiti"}.issubset(df_norm.columns):
        return pd.DataFrame(columns=["Squadra", "xG_Fatti", "xG_Subiti", "Aggiornato_Il"])

    df_norm["Squadra"] = df_norm["Squadra"].astype(str).str.strip()
    for col in ("xG_Fatti", "xG_Subiti"):
        df_norm[col] = pd.to_numeric(
            df_norm[col].astype(str).str.replace(",", ".", regex=False),
            errors="coerce",
        )

    df_norm = df_norm[df_norm["Squadra"] != ""].dropna(subset=["xG_Fatti", "xG_Subiti"])
    df_norm = df_norm[
        (df_norm["xG_Fatti"].between(0.05, 5.5))
        & (df_norm["xG_Subiti"].between(0.05, 5.5))
    ]
    if "Aggiornato_Il" not in df_norm.columns:
        df_norm["Aggiornato_Il"] = now_roma_str("%Y-%m-%d %H:%M")

    return df_norm[["Squadra", "xG_Fatti", "xG_Subiti", "Aggiornato_Il"]]


def _scarica_xg_da_feed_remoto(feed_url, api_key=""):
    headers = {"User-Agent": "DelphiPredictorPro/1.0"}
    if api_key:
        headers["X-API-Key"] = api_key
        headers["Authorization"] = f"Bearer {api_key}"

    timeout_val = max(8.0, float(XG_REQUEST_TIMEOUT))
    resp = requests.get(feed_url, headers=headers, timeout=timeout_val)
    resp.raise_for_status()

    content_type = resp.headers.get("Content-Type", "").lower()
    text = resp.text.strip()
    if "json" in content_type or text.startswith("[") or text.startswith("{"):
        payload = resp.json()
        records = payload.get("data", payload) if isinstance(payload, dict) else payload
        df_raw = pd.DataFrame(records)
    else:
        from io import StringIO
        df_raw = pd.read_csv(StringIO(text), sep=None, engine="python", encoding="utf-8-sig")

    return _normalizza_df_xg(df_raw)


def applica_filtro_gaussiano(valori, sigma):
    if len(valori) == 0:
        return 1.2

    pesi = []
    N = len(valori)
    for i in range(N):
        distanza = (N - 1) - i
        peso = math.exp(-(distanza ** 2) / (2 * (sigma ** 2)))
        pesi.append(peso)

    media_pesata = sum(v * p for v, p in zip(valori, pesi)) / sum(pesi)
    return media_pesata


def _calcola_xg_proxy_da_db_calcio(file_db_calcio):
    if not os.path.exists(file_db_calcio):
        return pd.DataFrame(columns=["Squadra", "xG_Fatti", "xG_Subiti", "Aggiornato_Il"])

    df_c = pd.read_csv(file_db_calcio)
    giocate = df_c[df_c["Status"] == "FINISHED"].copy()
    if giocate.empty:
        return pd.DataFrame(columns=["Squadra", "xG_Fatti", "xG_Subiti", "Aggiornato_Il"])

    squadre = sorted(set(giocate["HomeTeam"].dropna()).union(set(giocate["AwayTeam"].dropna())))
    now_str = now_roma_str("%Y-%m-%d %H:%M")
    righe = []

    for sq in squadre:
        sub = giocate[(giocate["HomeTeam"] == sq) | (giocate["AwayTeam"] == sq)].tail(15)
        if sub.empty:
            continue
        gf_vals = [float(r["FTHG"]) if r["HomeTeam"] == sq else float(r["FTAG"]) for _, r in sub.iterrows()]
        ga_vals = [float(r["FTAG"]) if r["HomeTeam"] == sq else float(r["FTHG"]) for _, r in sub.iterrows()]

        raw_xg_f = applica_filtro_gaussiano(gf_vals, sigma=6.5)
        raw_xg_s = applica_filtro_gaussiano(ga_vals, sigma=6.5)

        media_ref = 1.35
        peso_media = 0.25 if len(sub) >= 10 else 0.40
        xg_f = max(0.60, min(2.40, float((raw_xg_f * (1.0 - peso_media)) + (media_ref * peso_media))))
        xg_s = max(0.60, min(2.40, float((raw_xg_s * (1.0 - peso_media)) + (media_ref * peso_media))))

        righe.append({
            "Squadra": sq,
            "xG_Fatti": round(xg_f, 3),
            "xG_Subiti": round(xg_s, 3),
            "Aggiornato_Il": now_str,
        })

    return _normalizza_df_xg(pd.DataFrame(righe))


def _risolvi_logo_locale_pdf(logo_source, cache_dir=None):
    if not logo_source or not isinstance(logo_source, str):
        return None
    src = logo_source.strip()
    if os.path.exists(src):
        return src
    if not src.startswith(("http://", "https://")):
        return None
    clean_url = src.lower().split("?")[0]
    if clean_url.endswith(".svg"):
        return None

    target_dir = cache_dir or tempfile.gettempdir()
    digest = hashlib.md5(src.encode("utf-8")).hexdigest()
    ext = ".jpg" if clean_url.endswith((".jpg", ".jpeg")) else ".png"
    out_path = os.path.join(target_dir, f"delphi_logo_{digest}{ext}")

    if os.path.exists(out_path) and os.path.getsize(out_path) > 0:
        return out_path

    try:
        r = requests.get(src, timeout=4.0, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200 and r.content:
            with open(out_path, "wb") as f:
                f.write(r.content)
            return out_path
    except Exception:
        return None
    return None


def _recupera_logo_squadra_da_db(squadra_target):
    if not squadra_target or not os.path.exists(FILE_DB_CALCIO):
        return None
    try:
        df_c = pd.read_csv(FILE_DB_CALCIO)
        if df_c.empty:
            return None
        q = str(squadra_target).strip().lower()
        if "HomeCrest" in df_c.columns:
            m_h = df_c[df_c["HomeTeam"].astype(str).str.lower().str.contains(q, na=False)]
            if not m_h.empty:
                val = m_h.iloc[-1].get("HomeCrest")
                if pd.notna(val) and str(val).strip():
                    return str(val).strip()
        if "AwayCrest" in df_c.columns:
            m_a = df_c[df_c["AwayTeam"].astype(str).str.lower().str.contains(q, na=False)]
            if not m_a.empty:
                val = m_a.iloc[-1].get("AwayCrest")
                if pd.notna(val) and str(val).strip():
                    return str(val).strip()
    except Exception:
        return None
    return None


def aggiorna_database_xg():
    feed_url, api_key = _get_xg_config()
    df_esistente = pd.DataFrame(columns=["Squadra", "xG_Fatti", "xG_Subiti", "Aggiornato_Il"])
    if os.path.exists(FILE_DB_XG):
        try:
            norm_esistente = _normalizza_df_xg(
                pd.read_csv(FILE_DB_XG, sep=None, engine="python", encoding="utf-8-sig")
            )
            if isinstance(norm_esistente, pd.DataFrame):
                df_esistente = norm_esistente
        except Exception:
            pass

    fonte = ""
    df_nuovo = pd.DataFrame(columns=["Squadra", "xG_Fatti", "xG_Subiti", "Aggiornato_Il"])

    if feed_url:
        try:
            df_nuovo = _scarica_xg_da_feed_remoto(feed_url, api_key=api_key)
            if isinstance(df_nuovo, pd.DataFrame) and not df_nuovo.empty:
                fonte = "Feed remoto xG"
        except Exception as e:
            st.warning(f"⚠️ Feed xG remoto non raggiungibile ({e}): uso fallback da DB Calcio.")

    if df_nuovo is None or not isinstance(df_nuovo, pd.DataFrame):
        df_nuovo = pd.DataFrame(columns=["Squadra", "xG_Fatti", "xG_Subiti", "Aggiornato_Il"])

    if df_nuovo.empty:
        proxy = _calcola_xg_proxy_da_db_calcio(FILE_DB_CALCIO)
        if isinstance(proxy, pd.DataFrame) and not proxy.empty:
            df_nuovo = proxy
            fonte = "Proxy DB Calcio (merge con cache esistente)"

    if df_nuovo.empty and df_esistente.empty:
        st.warning("⚠️ Nessun dato xG disponibile: Delphi userà i gol reali.")
        return None

    if not df_esistente.empty and not df_nuovo.empty:
        map_old = {_normalizza_chiave_squadra(r["Squadra"]): r for _, r in df_esistente.iterrows()}
        for _, r in df_nuovo.iterrows():
            k = _normalizza_chiave_squadra(r["Squadra"])
            if k:
                map_old[k] = r
        df_finale = pd.DataFrame(list(map_old.values()))
    elif not df_nuovo.empty:
        df_finale = df_nuovo
    else:
        df_finale = df_esistente
        fonte = "Cache locale esistente"

    df_finale = _normalizza_df_xg(df_finale)
    df_finale.to_csv(FILE_DB_XG, index=False)

    st.session_state["xg_mem_cache"] = {}
    st.session_state["xg_remote_disabled"] = False
    _carica_mappa_xg_da_csv.clear()

    st.success(f"✅ Cache xG aggiornata ({len(df_finale)} squadre — {fonte}).")
    return df_finale


@st.cache_data(ttl=86400, show_spinner=False)
def _carica_mappa_xg_da_csv(file_path, mtime):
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
        key = _normalizza_chiave_squadra(r[col_team])
        gf = pd.to_numeric(r[col_gf], errors="coerce")
        ga = pd.to_numeric(r[col_ga], errors="coerce")
        if key and pd.notnull(gf) and pd.notnull(ga):
            if 0.05 <= float(gf) <= 5.5 and 0.05 <= float(ga) <= 5.5:
                mappa[key] = (float(gf), float(ga))
    return mappa


def _salva_xg_in_cache_csv(nome_squadra, xg_fatti, xg_subiti):
    try:
        cols = ["Squadra", "xG_Fatti", "xG_Subiti", "Aggiornato_Il"]
        if os.path.exists(FILE_DB_XG):
            df_old = pd.read_csv(FILE_DB_XG)
        else:
            df_old = pd.DataFrame(columns=cols)

        key_new = _normalizza_chiave_squadra(nome_squadra)
        if not df_old.empty and "Squadra" in df_old.columns:
            mask = df_old["Squadra"].apply(_normalizza_chiave_squadra) != key_new
            df_old = df_old[mask]

        nuova = pd.DataFrame([{
            "Squadra": nome_squadra,
            "xG_Fatti": round(float(xg_fatti), 3),
            "xG_Subiti": round(float(xg_subiti), 3),
            "Aggiornato_Il": now_roma_str("%Y-%m-%d %H:%M"),
        }])
        df_new = pd.concat([df_old, nuova], ignore_index=True)
        df_new.to_csv(FILE_DB_XG, index=False)
    except Exception:
        pass


@st.cache_data(ttl=21600, show_spinner=False)
def _fetch_xg_remoto_cached(slug_understat, stagione="2026"):
    if not slug_understat:
        return None, None
    url = f"https://understat.com/team/{slug_understat}/{stagione}"
    headers = {"User-Agent": "Mozilla/5.0"}
    try:
        resp = requests.get(url, headers=headers, timeout=XG_REQUEST_TIMEOUT)
        if resp.status_code != 200:
            return None, None
        return None, None
    except Exception:
        return None, None


def ottieni_xg_understat(nome_squadra, usa_remoto=False, stagione="2026"):
    if not nome_squadra:
        return None, None

    key = _normalizza_chiave_squadra(nome_squadra)
    mem_cache = st.session_state.setdefault("xg_mem_cache", {})
    if key in mem_cache:
        return mem_cache[key]

    mtime = os.path.getmtime(FILE_DB_XG) if os.path.exists(FILE_DB_XG) else 0
    mappa_csv = _carica_mappa_xg_da_csv(FILE_DB_XG, mtime)
    if key in mappa_csv:
        mem_cache[key] = mappa_csv[key]
        return mappa_csv[key]

    if usa_remoto and not st.session_state.get("xg_remote_disabled", False):
        slug = MAPPA_UNDERSTAT.get(str(nome_squadra).strip())
        xg_f, xg_s = _fetch_xg_remoto_cached(slug, stagione=stagione)
        if xg_f is not None and xg_s is not None:
            val = (float(xg_f), float(xg_s))
            mem_cache[key] = val
            _salva_xg_in_cache_csv(nome_squadra, xg_f, xg_s)
            return val
        st.session_state["xg_remote_disabled"] = True

    mem_cache[key] = (None, None)
    return None, None


def applica_blend_xg(att_h, dif_h, att_a, dif_a, xg_h, xg_a, peso_xg=0.30):
    xg_fatti_h, xg_subiti_h = xg_h
    xg_fatti_a, xg_subiti_a = xg_a
    if (
        xg_fatti_h is None or xg_subiti_h is None
        or xg_fatti_a is None or xg_subiti_a is None
    ):
        return att_h, dif_h, att_a, dif_a
    if not (
        0.05 <= xg_fatti_h <= 5.5 and 0.05 <= xg_subiti_h <= 5.5
        and 0.05 <= xg_fatti_a <= 5.5 and 0.05 <= xg_subiti_a <= 5.5
    ):
        return att_h, dif_h, att_a, dif_a
    peso_stat = 1.0 - peso_xg
    return (
        (att_h * peso_stat) + (xg_fatti_h * peso_xg),
        (dif_h * peso_stat) + (xg_subiti_h * peso_xg),
        (att_a * peso_stat) + (xg_fatti_a * peso_xg),
        (dif_a * peso_stat) + (xg_subiti_a * peso_xg),
    )


@st.cache_data(ttl=900, show_spinner=False)
def _costruisci_statistiche_minuti_memoria(df_giocate_json_tuple, squadre_tuple, refresh_token=0):
    if not df_giocate_json_tuple or not squadre_tuple:
        return pd.DataFrame(columns=COLONNE_MINUTI_GOL)

    records = [json.loads(item) for item in df_giocate_json_tuple]
    df_g = pd.DataFrame(records)
    if df_g.empty or "HomeTeam" not in df_g.columns or "AwayTeam" not in df_g.columns:
        return pd.DataFrame(columns=COLONNE_MINUTI_GOL)

    righe = []
    for sq in squadre_tuple:
        sub = df_g[(df_g["HomeTeam"] == sq) | (df_g["AwayTeam"] == sq)].tail(15)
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


def get_avg_goals_lega(giocate_df, codice_lega, fallback_df=None):
    base_df = fallback_df if fallback_df is not None else giocate_df
    sub = giocate_df[giocate_df['League'] == codice_lega]
    src = sub if len(sub) >= 20 else base_df
    val = pd.to_numeric(src['FTHG'], errors='coerce').mean()
    return max(1.1, float(val)) if pd.notnull(val) else 1.5


def aggiorna_database_minuti_gol(stagione="2026", forza_aggiornamento=True, mostra_anteprima=True):
    if not os.path.exists(FILE_DB_CALCIO):
        st.error("❌ Aggiorna prima il DB Calcio principale!")
        return None

    df_calcio = pd.read_csv(FILE_DB_CALCIO)
    giocate = df_calcio[df_calcio["Status"] == "FINISHED"].copy()
    if giocate.empty:
        st.warning("⚠️ Nessuna partita conclusa trovata nel DB Calcio per calcolare i tempi.")
        return None

    squadre_target = tuple(
        sorted(set(df_calcio["HomeTeam"].dropna()).union(set(df_calcio["AwayTeam"].dropna())))
    )
    if not squadre_target:
        st.warning("⚠️ Nessuna squadra trovata nel DB Calcio.")
        return None

    if "minuti_memoria_refresh_token" not in st.session_state:
        st.session_state["minuti_memoria_refresh_token"] = 0
    if forza_aggiornamento:
        st.session_state["minuti_memoria_refresh_token"] += 1

    cols_needed = [c for c in ["HomeTeam", "AwayTeam", "FTHG", "FTAG", "HTHG", "HTAG"] if c in giocate.columns]
    records = giocate[cols_needed].tail(800).to_dict("records")
    json_tuple = tuple(json.dumps(r, default=str) for r in records)

    df_minuti = _costruisci_statistiche_minuti_memoria(
        df_giocate_json_tuple=json_tuple,
        squadre_tuple=squadre_target,
        refresh_token=st.session_state["minuti_memoria_refresh_token"],
    )

    if not df_minuti.empty:
        st.session_state["df_minuti_gol_understat"] = df_minuti
        st.session_state["minuti_memoria_aggiornato"] = True
        st.success(f"✅ Storico Minuti Gol calcolato in memoria per {len(df_minuti)} squadre ({stagione})!")
        if mostra_anteprima:
            st.dataframe(df_minuti, use_container_width=True, hide_index=True)
        return df_minuti

    st.warning("⚠️ Nessun dato minuti recuperato. Controlla le partite concluse nel DB Calcio.")
    return None


def carica_minuti_in_memoria(stagione="2026", squadre_coinvolte=None, df_giocate=None):
    if "df_minuti_gol_understat" in st.session_state and isinstance(st.session_state["df_minuti_gol_understat"], pd.DataFrame):
        if not st.session_state["df_minuti_gol_understat"].empty:
            return st.session_state["df_minuti_gol_understat"]

    if df_giocate is not None and not df_giocate.empty and squadre_coinvolte:
        cols_needed = [c for c in ["HomeTeam", "AwayTeam", "FTHG", "FTAG", "HTHG", "HTAG"] if c in df_giocate.columns]
        records = df_giocate[cols_needed].tail(800).to_dict("records")
        json_tuple = tuple(json.dumps(r, default=str) for r in records)
        df_out = _costruisci_statistiche_minuti_memoria(
            df_giocate_json_tuple=json_tuple,
            squadre_tuple=tuple(sorted(set(squadre_coinvolte))),
            refresh_token=st.session_state.get("minuti_memoria_refresh_token", 0),
        )
        if not df_out.empty:
            st.session_state["df_minuti_gol_understat"] = df_out
            return df_out

    return None


def stima_quota(prob, aggio=0.0):
    if prob <= 0.001:
        return 99.00
    return round(1 / (prob * (1.0 + aggio)), 2)


def calcola_mpg_mug_da_db(casa, fuori, exp_h, exp_a, dist_1t_h=50.0, dist_2t_h=50.0, dist_1t_a=50.0, dist_2t_a=50.0, fatica=False, df_minuti=None):
    fasce = [(0, 15), (15, 30), (30, 45), (45, 60), (60, 75), (75, 90)]
    labels = [f"{a+1}-{b}'" for a, b in fasce]

    lam_tot = max(0.05, float(exp_h) + float(exp_a))
    p_no_gol = math.exp(-lam_tot)

    w_1t_h = float(dist_1t_h) if float(dist_1t_h) > 0 else 45.0
    w_1t_a = float(dist_1t_a) if float(dist_1t_a) > 0 else 45.0
    w_2t_h = float(dist_2t_h) if float(dist_2t_h) > 0 else 55.0
    w_2t_a = float(dist_2t_a) if float(dist_2t_a) > 0 else 55.0

    medie_mpg = []
    medie_mug = []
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
        avg_mpg_val = sum(medie_mpg) / len(medie_mpg)
        quota_1t += (30.0 - avg_mpg_val) * 0.006
    quota_1t = max(0.25, min(0.68, quota_1t))

    pesi_mpg_1t = [0.28, 0.36, 0.36]
    pesi_mpg_2t = [0.45, 0.35, 0.20]
    pesi_mpg = [p * quota_1t for p in pesi_mpg_1t] + [p * (1.0 - quota_1t) for p in pesi_mpg_2t]
    som_mpg = sum(pesi_mpg)
    mpg_probs = {lbl: (pesi_mpg[i] / som_mpg) * (1.0 - p_no_gol) for i, lbl in enumerate(labels)}

    quota_2t = ((w_2t_h + w_2t_a) / 200.0)
    if medie_mug:
        avg_mug_val = sum(medie_mug) / len(medie_mug)
        quota_2t += (avg_mug_val - 74.0) * 0.006
    quota_2t = max(0.35, min(0.80, quota_2t))

    fatica_boost = 1.15 if fatica else 1.0
    pesi_mug_1t = [0.12, 0.28, 0.60]
    pesi_mug_2t = [0.12, 0.23, 0.65 * fatica_boost]
    pesi_mug = [p * (1.0 - quota_2t) for p in pesi_mug_1t] + [p * quota_2t for p in pesi_mug_2t]
    som_mug = sum(pesi_mug)
    mug_probs = {lbl: (pesi_mug[i] / som_mug) * (1.0 - p_no_gol) for i, lbl in enumerate(labels)}

    top_mpg = sorted(mpg_probs.items(), key=lambda x: x[1], reverse=True)[:2]
    top_mug = sorted(mug_probs.items(), key=lambda x: x[1], reverse=True)[:2]

    mpg_str = ", ".join([f"{k} (Q: {stima_quota(v):.2f})" for k, v in top_mpg])
    mug_str = ", ".join([f"{k} (Q: {stima_quota(v):.2f})" for k, v in top_mug])

    return {
        "mpg_top2": mpg_str,
        "mug_top2": mug_str,
        "mpg_top3": mpg_str,
        "mug_top3": mug_str,
        "mpg_raw": mpg_probs,
        "mug_raw": mug_probs,
        "fonte_minuti": "Modello Tempi (Memoria)" if ha_dati_reali else "Modello Tempi (Base)",
        "media_mpg_str": f"{sum(medie_mpg)/len(medie_mpg):.1f}'" if medie_mpg else "N.D.",
        "media_mug_str": f"{sum(medie_mug)/len(medie_mug):.1f}'" if medie_mug else "N.D.",
    }


# --- 1. CONFIGURAZIONE ---
st.set_page_config(page_title="Delphi Predictor Pro", layout="wide")

LEAGUE_MAP = {
    'SA': 'Serie A', 'PL': 'Premier League', 'ELC': 'Championship',
    'PD': 'La Liga', 'BL1': 'Bundesliga', 'FL1': 'Ligue 1',
    'CL': 'UEFA Champions League', 'PPL': 'Primeira Liga', 'DED': 'Eredivisie',
    'BSA': 'Serie A Brasile'
}

LEGHE_EUROPEE = ['SA', 'PL', 'ELC', 'PD', 'BL1', 'FL1', 'CL', 'PPL', 'DED']

# --- 1.1. BANNER ---
if os.path.exists("banner.png"):
    st.image("banner.png", use_container_width=True)
else:
    st.markdown("<h1 style='text-align: center;'>⚽ Delphi Predictor Pro</h1>", unsafe_allow_html=True)


def pulisci_per_pdf(testo):
    if not testo:
        return ""
    pulito = "".join(
        ch for ch in str(testo)
        if ord(ch) < 0x2600 or ch in ("|", ":", "-", "/", "(", ")", ".", ",")
    ).strip()
    return pulito.encode("latin-1", "ignore").decode("latin-1")


def _disegna_box_pdf(pdf, titolo, testo, bg_rgb, border_rgb, h_riga=4.8, pad_y=2.0):
    testo_pulito = pulisci_per_pdf(testo or "").strip()
    if not testo_pulito:
        return

    x = 10
    larghezza = 190
    y_inizio = pdf.get_y()

    pdf.set_font("Arial", 'B', 8.5)
    titolo_pulito = pulisci_per_pdf(titolo)
    pdf.set_font("Arial", '', 8.5)
    righe = pdf.multi_cell(larghezza - 6, h_riga, testo_pulito, split_only=True)
    altezza = max(11.0, pad_y * 2 + 5.0 + len(righe) * h_riga)

    if y_inizio + altezza > (297 - 8):
        pdf.add_page()
        y_inizio = pdf.get_y()

    pdf.set_fill_color(*bg_rgb)
    pdf.set_draw_color(*border_rgb)
    pdf.set_line_width(0.6)
    pdf.rect(x, y_inizio, larghezza, altezza, 'DF')

    pdf.set_xy(x + 3, y_inizio + pad_y)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Arial", 'B', 8.5)
    pdf.cell(0, 4.8, titolo_pulito, ln=True)

    pdf.set_x(x + 3)
    pdf.set_font("Arial", '', 8.5)
    pdf.multi_cell(larghezza - 6, h_riga, testo_pulito)

    pdf.set_draw_color(0, 0, 0)
    pdf.set_line_width(0.2)
    pdf.set_text_color(0, 0, 0)
    pdf.set_y(y_inizio + altezza + 2.0)


def genera_pdf_pronostico(d):
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=8)
    pdf.add_page()

    pdf.set_fill_color(0, 96, 156)
    pdf.rect(0, 0, 210, 30, 'F')

    try:
        logo_h = _risolvi_logo_locale_pdf(d.get('logo_casa'))
        logo_a = _risolvi_logo_locale_pdf(d.get('logo_fuori'))
        if logo_h:
            pdf.image(logo_h, 15, 6, 18)
        if logo_a:
            pdf.image(logo_a, 175, 6, 18)
    except Exception:
        pass

    pdf.set_y(6)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Arial", 'B', 16)
    pdf.cell(0, 8, "DELPHI PREDICTOR PRO", ln=True, align='C')
    pdf.set_font("Arial", 'B', 12)
    pdf.cell(0, 7, "PRONOSTICI PARTITA", ln=True, align='C')

    pdf.set_text_color(0, 0, 0)
    pdf.set_y(33)

    pdf.set_font("Arial", 'B', 14)
    pdf.cell(0, 7, pulisci_per_pdf(d['Partita']), ln=True, align='C')

    pdf.set_font("Arial", 'I', 9.5)
    pdf.cell(0, 5.5, f"Campionato: {pulisci_per_pdf(d.get('League', 'N.D.'))}  |  Evento del {d['Data']} - Ore {d['Ora']}", ln=True, align='C')
    pdf.ln(1.5)

    alert_parti = []
    if d.get('is_big_match'):
        alert_parti.append("Big Match/Derby: probabile partita molto tattica.")
    if d.get('is_fine_stagione'):
        alert_parti.append("Allerta fine stagione: rush finale.")
    if not d.get('rodaggio_completato', True):
        alert_parti.append("Campionato in fase iniziale (< 5 match per squadra).")
    if alert_parti:
        _disegna_box_pdf(pdf, "ALERT MATCH", "  |  ".join(alert_parti), (135, 28, 38), (239, 68, 68))

    insight_txt = d.get('market_advice', '')
    if insight_txt:
        _disegna_box_pdf(pdf, "INSIGHT DELPHI", insight_txt, (16, 42, 67), (56, 189, 248))

    try:
        fiducia_val = int(str(d.get('Fiducia', '0')).replace('%', '').strip())
    except ValueError:
        fiducia_val = 0

    if fiducia_val >= 60:
        fid_txt = f"FIDUCIA ALTA ({fiducia_val}%): Ottima affidabilita per 1X2 e Risultati Esatti."
        fid_bg, fid_border = (15, 61, 46), (52, 211, 153)
    elif fiducia_val < 50:
        fid_txt = f"FIDUCIA BASSA ({fiducia_val}%): Match altamente imprevedibile. Valutare solo U/O 2.5 o NoBet."
        fid_bg, fid_border = (113, 63, 18), (250, 204, 21)
    else:
        fid_txt = f"FIDUCIA MEDIA ({fiducia_val}%): Valutazione equilibrata sui mercati principali."
        fid_bg, fid_border = (15, 61, 46), (52, 211, 153)

    _disegna_box_pdf(pdf, "FIDUCIA", fid_txt, fid_bg, fid_border)

    pdf.set_fill_color(240, 240, 240)
    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Arial", 'B', 9.5)
    y_hdr = pdf.get_y()
    pdf.set_xy(10, y_hdr)
    pdf.cell(95, 6, " Dettagli Tecnici", border=1, fill=True)
    pdf.set_xy(105, y_hdr)
    pdf.cell(95, 6, " Analisi Distribuzione Gol", border=1, fill=True)
    pdf.set_y(y_hdr + 6)

    pdf.set_font("Arial", '', 8.5)
    y_start = pdf.get_y()
    info_tec = f"Arbitro: {pulisci_per_pdf(d.get('arbitro', 'N.D.'))} (Impatto: {d.get('molt_arbitro', 1.0)}x)\nGol Finale (LG): {d['lg']:.2f}"
    pdf.set_xy(10, y_start)
    pdf.multi_cell(95, 5, info_tec, border=1)
    y_end_l = pdf.get_y()

    tempi_tec = f"Tempo con + gol: {pulisci_per_pdf(d['tempo_top'])}\nCasa: {d['dist_1t_h']}% 1T / {d['dist_2t_h']}% 2T  |  Ospite: {d['dist_1t_a']}% 1T / {d['dist_2t_a']}% 2T"
    pdf.set_xy(105, y_start)
    pdf.multi_cell(95, 5, tempi_tec, border=1)
    y_end_r = pdf.get_y()
    pdf.set_y(max(y_end_l, y_end_r) + 2.5)

    pdf.set_fill_color(240, 240, 240)
    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Arial", 'B', 9.5)
    y_fh = pdf.get_y()
    pdf.set_xy(10, y_fh)
    pdf.cell(95, 6, f" Forma {pulisci_per_pdf(d['casa_nome'])}", border=1, fill=True)
    pdf.set_xy(105, y_fh)
    pdf.cell(95, 6, f" Forma {pulisci_per_pdf(d['fuori_nome'])}", border=1, fill=True)
    pdf.set_y(y_fh + 6)

    pdf.set_font("Arial", '', 8.5)

    def converti_forma(trend_emoji):
        if not trend_emoji:
            return "N.D."
        t = trend_emoji.replace('🟢', ' V ').replace('🟡', ' N ').replace('🔴', ' P ')
        return pulisci_per_pdf(t)

    trend_h = converti_forma(d.get('Trend_Casa', ''))
    trend_a = converti_forma(d.get('Trend_Fuori', ''))

    y_fr = pdf.get_y()
    pdf.set_xy(10, y_fr)
    pdf.cell(95, 6, f"Ultime 4: {trend_h}  |  xG: {pulisci_per_pdf(d.get('xg_casa', 'N/D'))}", border=1, align='C')
    pdf.set_xy(105, y_fr)
    pdf.cell(95, 6, f"Ultime 4: {trend_a}  |  xG: {pulisci_per_pdf(d.get('xg_fuori', 'N/D'))}", border=1, align='C')
    pdf.set_y(y_fr + 8.5)

    # PRONOSTICI PRINCIPALI
    pdf.set_font("Arial", 'B', 10.5)
    pdf.set_fill_color(0, 96, 156)
    pdf.set_text_color(255, 255, 255)
    pdf.set_xy(10, pdf.get_y())
    pdf.cell(190, 7, " PRONOSTICI PRINCIPALI", border=1, fill=True, ln=True)

    y_p = pdf.get_y()
    pdf.set_fill_color(255, 255, 255)
    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Arial", 'B', 9.5)
    pdf.set_xy(10, y_p)
    pdf.cell(63, 7.5, f"Finale: {pulisci_per_pdf(d.get('1X2', 'N.D.'))}", border=1, fill=True, align='C')
    pdf.set_xy(73, y_p)
    pdf.cell(64, 7.5, f"1° Tempo: {pulisci_per_pdf(d.get('1X2 1°T', 'N.D.'))}", border=1, fill=True, align='C')
    pdf.set_xy(137, y_p)
    pdf.cell(63, 7.5, f"HT/FT: {pulisci_per_pdf(d.get('Esito HT/FT', 'N.D.'))}", border=1, fill=True, align='C')
    pdf.set_y(y_p + 10.0)

    # UNDER/OVER E GOL/NOGOL
    pdf.set_font("Arial", 'B', 10)
    pdf.set_fill_color(0, 96, 156)
    pdf.set_text_color(255, 255, 255)
    pdf.set_xy(10, pdf.get_y())
    pdf.cell(190, 7, " UNDER/OVER E GOL/NOGOL", border=1, fill=True, ln=True)

    y_u = pdf.get_y()
    p_over = 1 - d['pu']
    p_nogol = 1 - d['pg']
    esito_uo = "UNDER 2.5" if d['pu'] >= p_over else "OVER 2.5"
    esito_gng = "GOL" if d['pg'] >= p_nogol else "NO GOL"
    pdf.set_fill_color(255, 255, 255)
    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Arial", 'B', 9.5)
    pdf.set_xy(10, y_u)
    pdf.cell(95, 7.5, esito_uo, border=1, fill=True, align='C')
    pdf.set_xy(105, y_u)
    pdf.cell(95, 7.5, esito_gng, border=1, fill=True, align='C')
    pdf.set_y(y_u + 10.0)

    # SOMMA GOL
    pdf.set_font("Arial", 'B', 10)
    pdf.set_fill_color(0, 96, 156)
    pdf.set_text_color(255, 255, 255)
    pdf.set_xy(10, pdf.get_y())
    pdf.cell(190, 7, " SOMMA GOL", border=1, fill=True, ln=True)

    pdf.set_fill_color(255, 255, 255)
    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Arial", '', 8.5)
    pdf.cell(190, 5.5, f"SOMMA GOL FINALE: {pulisci_per_pdf(d.get('SGF', 'N.D.'))}", border=1, fill=True, ln=True)
    pdf.cell(190, 5.5, f"SOMMA GOL CASA: {pulisci_per_pdf(d.get('SGC', 'N.D.'))}", border=1, fill=True, ln=True)
    pdf.cell(190, 5.5, f"SOMMA GOL OSPITE: {pulisci_per_pdf(d.get('SGO', 'N.D.'))}", border=1, fill=True, ln=True)
    pdf.ln(2.5)

    # RISULTATI ESATTI
    pdf.set_font("Arial", 'B', 10)
    pdf.set_fill_color(0, 96, 156)
    pdf.set_text_color(255, 255, 255)
    pdf.set_xy(10, pdf.get_y())
    pdf.cell(190, 7, " RISULTATI ESATTI", border=1, fill=True, ln=True)

    pdf.set_fill_color(255, 255, 255)
    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Arial", '', 8.5)
    pdf.multi_cell(190, 5, f"TOP 6 RE FINALI: {pulisci_per_pdf(d.get('Top 6 RE Finali', 'N.D.'))}", border=1, fill=True)
    pdf.cell(190, 5.5, f"TOP 3 RE 1°T: {pulisci_per_pdf(d.get('Top 3 RE 1°T', 'N.D.'))}", border=1, fill=True, ln=True)
    pdf.ln(2.5)

    pdf.cell(190, 5.5, f"TOP 3 HT/FT: {pulisci_per_pdf(d.get('Top 3 HT/FT', 'N.D.'))}", border=1, fill=True, ln=True)
    pdf.ln(2.5)

    # MPG & MUG
    pdf.set_font("Arial", 'B', 10)
    pdf.set_fill_color(0, 96, 156)
    pdf.set_text_color(255, 255, 255)
    pdf.set_xy(10, pdf.get_y())
    pdf.cell(190, 7, " MINUTO PRIMO GOL (MPG) E ULTIMO GOL (MUG)", border=1, fill=True, ln=True)

    pdf.set_fill_color(255, 255, 255)
    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Arial", '', 8.5)
    pdf.cell(190, 5.5, f"TOP 2 FASCE MPG (Primo Gol): {pulisci_per_pdf(d.get('mpg_top2', d.get('mpg_top3', 'N.D.')))}", border=1, fill=True, ln=True)
    pdf.cell(190, 5.5, f"TOP 2 FASCE MUG (Ultimo Gol): {pulisci_per_pdf(d.get('mug_top2', d.get('mug_top3', 'N.D.')))}", border=1, fill=True, ln=True)
    pdf.cell(190, 5.5, f"Fonte: {pulisci_per_pdf(d.get('fonte_minuti', 'N.D.'))} | Media MPG: {pulisci_per_pdf(d.get('media_mpg_str', 'N.D.'))} | Media MUG: {pulisci_per_pdf(d.get('media_mug_str', 'N.D.'))}", border=1, fill=True, ln=True)

    return pdf.output(dest='S').encode('latin-1', errors='replace')


def check_1x2(pred, home, away):
    if home > away:
        d = "1"
    elif away > home:
        d = "2"
    else:
        d = "X"
    return str(pred).strip() == d


def check_uo(pred, home, away):
    total = home + away
    d = "OVER 2.5" if total > 2.5 else "UNDER 2.5"
    return str(pred).strip().upper() == d


def check_gng(pred, home, away):
    d = "GOL" if home > 0 and away > 0 else "NOGOL"
    return str(pred).strip().upper() == d


def check_in_list(pred_string, value_to_find):
    preds = [p.strip() for p in str(pred_string).split(",")]
    return str(value_to_find).strip() in [p.strip() for p in preds]


def estrai_fasce_da_stringa(pred_string):
    if not pred_string or str(pred_string).strip() in ["", "N/D", "nan", "None"]:
        return []
    fasce = []
    for parte in str(pred_string).split(","):
        pulita = re.sub(r'\s*\(Q:\s*[^)]+\)', '', parte).strip()
        if pulita:
            fasce.append(pulita)
    return fasce


def check_mpg_top2(pred_mpg_str, h, a, ph, pa):
    fasce = estrai_fasce_da_stringa(pred_mpg_str)
    if not fasce:
        return False
    gol_1t = (ph + pa) > 0
    gol_2t = ((h - ph) + (a - pa)) > 0
    if not gol_1t and not gol_2t:
        return False
    ha_1t = any(f in FASCE_1T for f in fasce)
    ha_2t = any(f in FASCE_2T for f in fasce)
    return (gol_1t and ha_1t) or (not gol_1t and gol_2t and ha_2t)


def check_mug_top2(pred_mug_str, h, a, ph, pa):
    fasce = estrai_fasce_da_stringa(pred_mug_str)
    if not fasce:
        return False
    gol_1t = (ph + pa) > 0
    gol_2t = ((h - ph) + (a - pa)) > 0
    if not gol_1t and not gol_2t:
        return False
    if gol_2t:
        return any(f in FASCE_2T for f in fasce)
    return any(f in FASCE_1T for f in fasce)


# --- 3. FUNZIONI DATABASE ---
def get_db_columns():
    return [
        "Data", "Ora", "League", "Partita", "Fiducia", "Affidabilità", "Categoria",
        "1X2", "1X2 1°T", "Esito HT/FT", "U/O 2.5", "G/NG", "SGF", "SGC", "SGO",
        "Top 6 RE Finali", "Top 3 RE 1°T", "Top 3 HT/FT", "MPG Top 2", "MUG Top 2",
        "Fatica", "Match_ID", "Risultato_Reale", "PT_Reale"
    ]


def inizializza_db():
    columns = get_db_columns()
    if not os.path.exists(FILE_DB_PRONOSTICI):
        df = pd.DataFrame(columns=columns)
        df.to_csv(FILE_DB_PRONOSTICI, index=False)
    else:
        try:
            df = pd.read_csv(FILE_DB_PRONOSTICI)
            mancanti = [c for c in columns if c not in df.columns]
            if mancanti:
                for c in mancanti:
                    df[c] = "N/D"
                df.to_csv(FILE_DB_PRONOSTICI, index=False)
        except Exception:
            df = pd.DataFrame(columns=columns)
            df.to_csv(FILE_DB_PRONOSTICI, index=False)


inizializza_db()


def crea_backup_automatico():
    if not os.path.exists("backups"):
        os.makedirs("backups")

    if os.path.exists(FILE_DB_PRONOSTICI):
        if os.path.getsize(FILE_DB_PRONOSTICI) < 50:
            return
        data_oggi = now_roma_str("%Y-%m-%d")
        nome_backup = f"backups/pronostici_backup_{data_oggi}.csv"

        if not os.path.exists(nome_backup):
            try:
                df_backup = pd.read_csv(FILE_DB_PRONOSTICI)
                df_backup.to_csv(nome_backup, index=False)
                files = [os.path.join("backups", f) for f in os.listdir("backups") if f.endswith(".csv")]
                files.sort(key=os.path.getmtime)
                while len(files) > 10:
                    os.remove(files.pop(0))
            except Exception as e:
                print(f"Errore backup: {e}")


def ripristina_ultimo_backup():
    if not os.path.exists("backups"):
        return False, "Cartella backup non trovata."
    files = [os.path.join("backups", f) for f in os.listdir("backups") if f.startswith("pronostici_backup")]
    files.sort(key=os.path.getmtime)
    if not files:
        return False, "Nessun file di backup disponibile."

    ultimo_file = files[-1]
    try:
        df_backup = pd.read_csv(ultimo_file)
        if df_backup.empty:
            return False, "L'ultimo backup trovato è vuoto!"
        df_backup.to_csv(FILE_DB_PRONOSTICI, index=False)
        return True, f"Ripristinato backup del: {format_mtime_roma(ultimo_file)}"
    except Exception as e:
        return False, f"Errore durante il ripristino: {e}"


def normalizza_match_id(val):
    s = str(val).strip()
    if s in ("", "N/A", "N/D", "nan", "None"):
        return ""
    try:
        return str(int(float(s)))
    except ValueError:
        return s


def salva_completo_in_locale(d_dict):
    try:
        columns = get_db_columns()
        df_old = pd.read_csv(FILE_DB_PRONOSTICI) if os.path.exists(FILE_DB_PRONOSTICI) else pd.DataFrame(columns=columns)
        dati_puliti = d_dict.copy()
        campi_da_pulire = ["SGF", "SGC", "SGO", "Top 6 RE Finali", "Top 3 RE 1°T", "Top 3 HT/FT", "MPG Top 2", "MUG Top 2"]
        for campo in campi_da_pulire:
            if campo in dati_puliti:
                dati_puliti[campo] = re.sub(r'\s\(Q:\s\d+\.\d+\)', '', str(dati_puliti[campo]))

        nuova_riga = {col: dati_puliti.get(col, "N/D") for col in columns}
        nuovo_id = normalizza_match_id(nuova_riga.get("Match_ID"))

        if not df_old.empty and nuovo_id:
            ids_esistenti = df_old["Match_ID"].apply(normalizza_match_id)
            df_old = df_old[ids_esistenti != nuovo_id]

        df_updated = pd.concat([df_old, pd.DataFrame([nuova_riga])], ignore_index=True)
        df_updated.to_csv(FILE_DB_PRONOSTICI, index=False)
        crea_backup_automatico()
        return True
    except Exception as e:
        st.error(f"❌ Errore salvataggio: {e}")
        return False


def calcola_trend_forma(df_giocate, squadra):
    ultime = df_giocate[(df_giocate['HomeTeam'] == squadra) | (df_giocate['AwayTeam'] == squadra)].tail(4)
    if ultime.empty:
        return "N.D.", 1.0

    punti = 0
    stringa_trend = []
    for _, r in ultime.iterrows():
        is_home = r['HomeTeam'] == squadra
        goal_fatti = r['FTHG'] if is_home else r['FTAG']
        goal_subiti = r['FTAG'] if is_home else r['FTHG']

        if goal_fatti > goal_subiti:
            punti += 3
            stringa_trend.append("🟢")
        elif goal_fatti == goal_subiti:
            punti += 1
            stringa_trend.append("🟡")
        else:
            stringa_trend.append("🔴")

    moltiplicatore = round(0.92 + (punti / 12) * 0.16, 2)
    return "".join(stringa_trend), moltiplicatore


# --- 4. FUNZIONI AGGIORNAMENTO API ---
def aggiorna_database_calcio():
    headers = {'X-Auth-Token': API_TOKEN}
    competitions = ['SA', 'PL', 'ELC', 'PD', 'BL1', 'FL1', 'CL', 'PPL', 'DED', 'BSA']

    rows = []
    log_report = []
    progress_bar = st.progress(0)
    status_text = st.empty()

    try:
        for i, comp in enumerate(competitions):
            status_text.text(f"Scarico {comp}...")
            url = f"https://api.football-data.org/v4/competitions/{comp}/matches"
            r = requests.get(url, headers=headers)

            if r.status_code == 200:
                matches = r.json().get('matches', [])
                conteggio_match = len(matches)

                if conteggio_match > 0:
                    prima_data = matches[0]['utcDate'][:10]
                    ultima_data = matches[-1]['utcDate'][:10]
                    log_report.append({
                        'Lega': comp, 'Match Estratti': conteggio_match,
                        'Data Primo Match': prima_data, 'Data Ultimo Match': ultima_data, 'Stato': '✅ OK'
                    })
                else:
                    log_report.append({
                        'Lega': comp, 'Match Estratti': 0, 'Data Primo Match': '-', 'Data Ultimo Match': '-', 'Stato': '⚠️ VUOTO'
                    })

                for m in matches:
                    home = m['homeTeam']['shortName'] or m['homeTeam']['name']
                    away = m['awayTeam']['shortName'] or m['awayTeam']['name']
                    home_crest = m['homeTeam'].get('crest', '')
                    away_crest = m['awayTeam'].get('crest', '')
                    ref = m['referees'][0]['name'] if m.get('referees') else 'N.D.'
                    rows.append([
                        comp, m['utcDate'], home, away, m['status'],
                        m['score']['fullTime']['home'], m['score']['fullTime']['away'],
                        m['score']['halfTime']['home'], m['score']['halfTime']['away'],
                        ref, m['id'], home_crest, away_crest
                    ])
            else:
                log_report.append({
                    'Lega': comp, 'Match Estratti': 0, 'Data Primo Match': '-', 'Data Ultimo Match': '-', 'Stato': f'❌ Errore API {r.status_code}'
                })

            time.sleep(1)
            progress_bar.progress((i + 1) / len(competitions))

        df_new = pd.DataFrame(rows, columns=[
            'League', 'Date', 'HomeTeam', 'AwayTeam', 'Status',
            'FTHG', 'FTAG', 'HTHG', 'HTAG', 'Referee', 'ID', 'HomeCrest', 'AwayCrest'
        ])
        df_new.to_csv(FILE_DB_CALCIO, index=False)

        status_text.empty()
        st.success("✅ Database Calcio aggiornato con successo! Loghi acquisiti.")

        with st.expander("📋 Mostra Report Dettagliato API", expanded=True):
            df_log = pd.DataFrame(log_report)
            df_log['Lega'] = df_log['Lega'].map(lambda x: LEAGUE_MAP.get(x, x))
            st.dataframe(df_log, use_container_width=True, hide_index=True)

            leghe_anomale = df_log[(df_log['Match Estratti'] < 100) & (df_log['Match Estratti'] > 0)]['Lega'].tolist()
            leghe_vuote = df_log[df_log['Match Estratti'] == 0]['Lega'].tolist()

            if leghe_vuote:
                st.error(f"❌ Nessun dato disponibile per: {', '.join(leghe_vuote)}.")
            if leghe_anomale:
                st.warning(f"⚠️ Attenzione: Il fornitore API sta inviando calendari incompleti per: **{', '.join(leghe_anomale)}**.")

    except Exception as e:
        st.error(f"Errore aggiornamento dati: {e}")


def aggiorna_risultati_pronostici():
    if not os.path.exists(FILE_DB_PRONOSTICI):
        return
    df = pd.read_csv(FILE_DB_PRONOSTICI)
    headers = {'X-Auth-Token': API_TOKEN}

    changes = 0
    progress_bar = st.progress(0)
    ids_gia_verificati = set()

    for i, row in df.iterrows():
        match_id_norm = normalizza_match_id(row.get('Match_ID'))
        if row.get('Risultato_Reale') == "N/D" and match_id_norm:
            if match_id_norm in ids_gia_verificati:
                progress_bar.progress((i + 1) / len(df))
                continue
            try:
                match_id = int(match_id_norm)
                url = f"https://api.football-data.org/v4/matches/{match_id}"
                r = requests.get(url, headers=headers)
                if r.status_code == 200:
                    data = r.json()
                    if data.get('status') == 'FINISHED':
                        score = data.get('score', {})
                        f_h = score.get('fullTime', {}).get('home')
                        f_a = score.get('fullTime', {}).get('away')
                        p_h = score.get('halfTime', {}).get('home')
                        p_a = score.get('halfTime', {}).get('away')

                        if f_h is not None and f_a is not None:
                            mask_id = df['Match_ID'].apply(normalizza_match_id) == match_id_norm
                            df.loc[mask_id, 'Risultato_Reale'] = f"{int(f_h)}-{int(f_a)}"
                            if p_h is not None and p_a is not None:
                                df.loc[mask_id, 'PT_Reale'] = f"{int(p_h)}-{int(p_a)}"
                            ids_gia_verificati.add(match_id_norm)
                            changes += 1
                time.sleep(1)
            except Exception as e:
                print(f"Errore check match {row.get('Match_ID')}: {e}")
        progress_bar.progress((i + 1) / len(df))

    if changes > 0:
        df.to_csv(FILE_DB_PRONOSTICI, index=False)
        crea_backup_automatico()
        st.success(f"Aggiornati {changes} risultati!")
    else:
        st.info("Nessun nuovo risultato trovato.")


def genera_pronostici_massivi(giorni_anticipo=7):
    if not os.path.exists(FILE_DB_CALCIO):
        st.error("❌ Aggiorna prima il DB Calcio!")
        return

    df_calcio = pd.read_csv(FILE_DB_CALCIO)
    df_calcio['Date'] = pd.to_datetime(df_calcio['Date'], utc=True)
    today = pd.Timestamp.now(tz='UTC').normalize()
    limite = today + pd.Timedelta(days=giorni_anticipo)

    match_validi = df_calcio[
        (df_calcio['Status'].isin(['TIMED', 'SCHEDULED'])) &
        (df_calcio['Date'].dt.normalize() >= today) &
        (df_calcio['Date'].dt.normalize() <= limite)
    ]

    columns = get_db_columns()
    if os.path.exists(FILE_DB_PRONOSTICI):
        df_pron = pd.read_csv(FILE_DB_PRONOSTICI)
        id_fatti = df_pron['Match_ID'].apply(normalizza_match_id).tolist()
    else:
        df_pron = pd.DataFrame(columns=columns)
        id_fatti = []

    match_da_fare = match_validi[~match_validi['ID'].apply(normalizza_match_id).isin(id_fatti)]
    if match_da_fare.empty:
        st.info(f"👍 Tutti i match dei prossimi {giorni_anticipo} giorni sono già stati pronosticati e salvati!")
        return

    st.info(f"⏳ Calcolo in corso per {len(match_da_fare)} nuovi match... (Potrebbe richiedere un paio di minuti)")
    progress_bar = st.progress(0)
    nuove_righe = []

    for i, row in match_da_fare.reset_index().iterrows():
        try:
            res = esegui_analisi(row['HomeTeam'], match_id_target=row['ID'])
            if res and normalizza_match_id(res.get('Match_ID')) == normalizza_match_id(row['ID']):
                dati_puliti = res.copy()
                campi_da_pulire = ["SGF", "SGC", "SGO", "Top 6 RE Finali", "Top 3 RE 1°T", "Top 3 HT/FT", "MPG Top 2", "MUG Top 2"]
                for campo in campi_da_pulire:
                    if campo in dati_puliti:
                        dati_puliti[campo] = re.sub(r'\s\(Q:\s\d+\.\d+\)', '', str(dati_puliti[campo]))

                f_h = controlla_fatica(df_calcio, res['casa_nome'], res['Data'])
                f_a = controlla_fatica(df_calcio, res['fuori_nome'], res['Data'])
                dati_puliti['Fatica'] = "SÌ" if (f_h or f_a) else "NO"

                nuova_riga = {col: dati_puliti.get(col, "N/D") for col in columns}
                nuove_righe.append(nuova_riga)
        except Exception:
            pass
        progress_bar.progress((i + 1) / len(match_da_fare))

    if nuove_righe:
        df_updated = pd.concat([df_pron, pd.DataFrame(nuove_righe)], ignore_index=True)
        df_updated.to_csv(FILE_DB_PRONOSTICI, index=False)
        crea_backup_automatico()
        st.success(f"🚀 Fatto! Aggiunti {len(nuove_righe)} nuovi pronostici al database in un solo colpo.")
        time.sleep(2)
        st.rerun()


# --- 5. LOGICA MATEMATICA E ANALISI ---
def poisson_probability(actual, average):
    if average <= 0:
        average = 0.01
    return (math.pow(average, actual) * math.exp(-average)) / math.factorial(actual)


def analizza_severita_arbitro(df, nome_arbitro):
    if not nome_arbitro or nome_arbitro == 'N.D.' or df.empty:
        return 1.0
    try:
        partite = df[df['Referee'].str.contains(str(nome_arbitro), na=False, case=False)]
        if len(partite) < 3:
            return 1.0
        media_tot = (df['FTHG'] + df['FTAG']).mean()
        media_arb = (partite['FTHG'] + partite['FTAG']).mean()
        if pd.isna(media_arb) or pd.isna(media_tot):
            return 1.0
        return round(max(0.8, min(1.3, media_tot / media_arb)), 2)
    except Exception:
        return 1.0


def controlla_fatica(df, squadra, data_match_str):
    try:
        data_m = pd.to_datetime(data_match_str, dayfirst=True).normalize()
        storico = df[(df['Status'] == 'FINISHED') &
                     ((df['HomeTeam'] == squadra) | (df['AwayTeam'] == squadra))].copy()
        if storico.empty:
            return False
        storico['Date_dt'] = pd.to_datetime(storico['Date'], utc=True).dt.tz_localize(None).dt.normalize()
        ultima_partita = storico[storico['Date_dt'] < data_m]['Date_dt'].max()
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
    p = prob_modello
    q = 1.0 - p
    kelly_fraction = (b * p - q) / b
    if kelly_fraction <= 0:
        return 0.0
    return round(kelly_fraction * frazione * 100, 2)


def analizza_pericolosita_tempi(df_giocate, squadra):
    ultime = df_giocate[(df_giocate['HomeTeam'] == squadra) | (df_giocate['AwayTeam'] == squadra)].tail(15)
    gol_fatti_1t, gol_fatti_2t, match_validi = 0, 0, 0
    for _, r in ultime.iterrows():
        is_home = r['HomeTeam'] == squadra
        f_tot = r['FTHG'] if is_home else r['FTAG']
        h_1t = r.get('HTHG') if is_home else r.get('HTAG')
        if pd.notnull(h_1t):
            gol_fatti_1t += h_1t
            gol_fatti_2t += (f_tot - h_1t)
            match_validi += 1
    if match_validi == 0:
        return 0.0, 0.0
    tot = gol_fatti_1t + gol_fatti_2t
    if tot == 0:
        return 0.0, 0.0
    return round((gol_fatti_1t / tot * 100), 1), round((gol_fatti_2t / tot * 100), 1)


def analizza_h2h(df_giocate, casa, fuori):
    storico = df_giocate[
        ((df_giocate['HomeTeam'] == casa) & (df_giocate['AwayTeam'] == fuori)) |
        ((df_giocate['HomeTeam'] == fuori) & (df_giocate['AwayTeam'] == casa))
    ].tail(5)
    if storico.empty:
        return 1.0, 1.0, "Nessun precedente recente"
    punti_casa = 0
    gol_casa, gol_fuori = 0, 0
    for _, r in storico.iterrows():
        if r['HomeTeam'] == casa:
            gol_casa += r['FTHG']
            gol_fuori += r['FTAG']
            if r['FTHG'] > r['FTAG']:
                punti_casa += 3
            elif r['FTHG'] == r['FTAG']:
                punti_casa += 1
        else:
            gol_casa += r['FTAG']
            gol_fuori += r['FTHG']
            if r['FTAG'] > r['FTHG']:
                punti_casa += 3
            elif r['FTAG'] == r['FTHG']:
                punti_casa += 1
    win_rate = punti_casa / (len(storico) * 3)
    bonus_h2h_casa = round(0.9 + (win_rate * 0.2), 2)
    return bonus_h2h_casa, round(2.0 - bonus_h2h_casa, 2), f"Ultimi {len(storico)} match: {punti_casa} pt fatti dal team casa"


def get_stats(team, is_home_side, df_giocate):
    if 'Date' in df_giocate.columns:
        df_giocate = df_giocate.copy()
        df_giocate['Date'] = pd.to_datetime(df_giocate['Date'], utc=True, errors='coerce')
        df_giocate = df_giocate.sort_values('Date')
    t = df_giocate[(df_giocate['HomeTeam'] == team) | (df_giocate['AwayTeam'] == team)].tail(15)
    if t.empty:
        return 1.2, 1.2

    gf_list = t.apply(lambda r: r['FTHG'] if r['HomeTeam'] == team else r['FTAG'], axis=1).tolist()
    gs_list = t.apply(lambda r: r['FTAG'] if r['HomeTeam'] == team else r['FTHG'], axis=1).tolist()
    gf_all = applica_filtro_gaussiano(gf_list, sigma=5.0)
    gs_all = applica_filtro_gaussiano(gs_list, sigma=5.0)

    stats_condizione = t[t['HomeTeam'] == team] if is_home_side else t[t['AwayTeam'] == team]
    if not stats_condizione.empty and len(stats_condizione) >= 3:
        gf_cond = applica_filtro_gaussiano((stats_condizione['FTHG'] if is_home_side else stats_condizione['FTAG']).tolist(), sigma=3.0)
        gs_cond = applica_filtro_gaussiano((stats_condizione['FTAG'] if is_home_side else stats_condizione['FTHG']).tolist(), sigma=3.0)
        gf = (gf_cond * 0.7) + (gf_all * 0.3)
        gs = (gs_cond * 0.7) + (gs_all * 0.3)
    else:
        gf, gs = gf_all, gs_all
    return max(0.5, gf), max(0.5, gs)


MERCATI_STATISTICHE = [
    '1X2', '1X2 1°T', 'Esito HT/FT',
    'U/O 2.5', 'G/NG', 'SGF',
    'SGC (Casa)', 'SGO (Ospite)', 'RE Finali',
    'RE 1°T', 'Top 3 HT/FT', 'MPG (Top 2)', 'MUG (Top 2)'
]

MERCATI_PDF_STATISTICHE = [
    "1X2", "1X2 1°T", "U/O 2.5",
    "G/NG", "SGF", "SGC (Casa)",
    "SGO (Ospite)", "RE Finali", "RE 1°T",
    "Top 3 HT/FT", "MPG (Top 2)", "MUG (Top 2)",
]


def valuta_mercati_riga(row, h, a, ph, pa, real_htft):
    return {
        '1X2': check_1x2(row['1X2'], h, a),
        '1X2 1°T': check_1x2(row.get('1X2 1°T', 'N/D'), ph, pa),
        'Esito HT/FT': str(row.get('Esito HT/FT', 'N/D')).replace("/", "-") == real_htft,
        'U/O 2.5': check_uo(row['U/O 2.5'], h, a),
        'G/NG': check_gng(row['G/NG'], h, a),
        'SGF': check_in_list(row['SGF'], h + a),
        'SGC (Casa)': check_in_list(row['SGC'], h),
        'SGO (Ospite)': check_in_list(row['SGO'], a),
        'RE Finali': check_in_list(row['Top 6 RE Finali'], row['Risultato_Reale']),
        'RE 1°T': check_in_list(row['Top 3 RE 1°T'], f"{ph}-{pa}"),
        'Top 3 HT/FT': check_in_list(row['Top 3 HT/FT'], real_htft),
        'MPG (Top 2)': check_mpg_top2(row.get('MPG Top 2', 'N/D'), h, a, ph, pa),
        'MUG (Top 2)': check_mug_top2(row.get('MUG Top 2', 'N/D'), h, a, ph, pa),
    }


def _calcola_stats_mercati(df_sub, mercati=None):
    lista_mercati = mercati or MERCATI_STATISTICHE
    stats = {k: [0, 0] for k in lista_mercati}
    valid_matches = 0
    for _, row in df_sub.iterrows():
        try:
            h, a = map(int, str(row['Risultato_Reale']).split('-'))
            ph, pa = map(int, str(row['PT_Reale']).split('-'))
            real_1t = "1" if ph > pa else ("2" if pa > ph else "X")
            real_ft = "1" if h > a else ("2" if a > h else "X")
            real_htft = f"{real_1t}-{real_ft}"
            esiti = valuta_mercati_riga(row, h, a, ph, pa, real_htft)
            valid_matches += 1
            for mercato in lista_mercati:
                if mercato in esiti:
                    stats[mercato][1] += 1
                    if esiti[mercato]:
                        stats[mercato][0] += 1
        except Exception:
            continue
    return stats, valid_matches


def genera_pdf_statistiche_singola_pagina(titolo_report, sottotitolo, blocchi):
    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=False)
    pdf.add_page()

    pdf.set_fill_color(0, 96, 156)
    pdf.rect(0, 0, 210, 22, "F")
    pdf.set_xy(10, 4)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Arial", "B", 13)
    pdf.cell(0, 7, pulisci_per_pdf(f"DELPHI PREDICTOR PRO - {titolo_report}"), ln=True, align="C")
    pdf.set_font("Arial", "", 8.5)
    pdf.cell(0, 5, pulisci_per_pdf(f"{sottotitolo}  |  Generato: {now_roma_str('%d/%m/%Y %H:%M')}"), ln=True, align="C")

    y = 25
    margin_x = 8
    larg_tot = 210 - 2 * margin_x

    n_blocchi = max(1, len(blocchi))
    gap_blocco = 2.5 if n_blocchi > 1 else 4.0
    h_disponibile = 297 - y - 6 - gap_blocco * (n_blocchi - 1)
    h_blocco = h_disponibile / n_blocchi

    n_righe_grid = math.ceil(len(MERCATI_STATISTICHE) / 3)

    for etichetta, df_sub in blocchi:
        stats, n_match = _calcola_stats_mercati(df_sub)

        pdf.set_fill_color(24, 34, 48)
        pdf.set_text_color(255, 255, 255)
        pdf.set_font("Arial", "B", 8.5)
        pdf.set_xy(margin_x, y)
        pdf.cell(larg_tot, 5.2, pulisci_per_pdf(f"  {etichetta}  ({n_match} match)"), fill=True, ln=True)

        y_grid = y + 6.2
        h_grid_area = max(30.0, h_blocco - 7.5)
        cell_h = h_grid_area / n_righe_grid
        cell_w = larg_tot / 3.0

        keys = list(stats.keys())
        for idx, market in enumerate(keys):
            r = idx // 3
            c = idx % 3
            x = margin_x + c * cell_w
            yy = y_grid + r * cell_h

            v_ok, v_tot = stats[market]
            wr = (v_ok / v_tot) if v_tot > 0 else 0.0
            is_gold = v_tot > 0 and wr >= 0.75

            if is_gold:
                pdf.set_fill_color(255, 248, 214)
                pdf.set_draw_color(212, 175, 55)
            else:
                pdf.set_fill_color(248, 250, 252)
                pdf.set_draw_color(203, 213, 225)

            pdf.rect(x + 0.5, yy + 0.4, cell_w - 1.0, max(6.0, cell_h - 1.0), "DF")

            pdf.set_xy(x + 1.8, yy + 1.0)
            pdf.set_text_color(15, 23, 42)
            pdf.set_font("Arial", "B", 7.2)
            label_txt = f"{market} [GOLD]" if is_gold else market
            pdf.cell(cell_w - 3.5, 3.2, pulisci_per_pdf(label_txt))

            pdf.set_xy(x + 1.8, yy + 4.3)
            pdf.set_font("Arial", "B", 7.8)
            val_txt = f"{wr:.1%} ({v_ok}/{v_tot})" if v_tot > 0 else "N/D"
            pdf.cell(cell_w - 3.5, 3.4, pulisci_per_pdf(val_txt))

            bar_x = x + 1.8
            bar_y = min(yy + cell_h - 2.6, yy + 8.2)
            bar_w = cell_w - 3.6
            bar_h = 1.8
            if bar_y + bar_h <= yy + cell_h - 0.8:
                pdf.set_fill_color(226, 232, 240)
                pdf.rect(bar_x, bar_y, bar_w, bar_h, "F")
                if v_tot > 0:
                    fill_w = max(0.5, bar_w * min(1.0, wr))
                    if is_gold:
                        pdf.set_fill_color(234, 179, 8)
                    else:
                        pdf.set_fill_color(59, 130, 246)
                    pdf.rect(bar_x, bar_y, fill_w, bar_h, "F")

        y += h_blocco + gap_blocco

    return pdf.output(dest="S").encode("latin-1", errors="replace")


def genera_pdf_statistiche_squadra(squadra_target, titolo_report, sottotitolo, blocchi, logo_source=None):
    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=False)
    pdf.add_page()

    pdf.set_fill_color(0, 96, 156)
    pdf.rect(0, 0, 210, 22, "F")

    logo_locale = _risolvi_logo_locale_pdf(logo_source) or _risolvi_logo_locale_pdf(
        _recupera_logo_squadra_da_db(squadra_target)
    )
    if logo_locale:
        try:
            pdf.image(logo_locale, x=10, y=3, w=16, h=16)
        except Exception:
            pass

    x_testo = 31 if logo_locale else 10
    larg_testo = 210 - x_testo - 8

    pdf.set_xy(x_testo, 3.8)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Arial", "B", 12.5)
    pdf.cell(larg_testo, 6.5, pulisci_per_pdf(f"DELPHI PREDICTOR PRO - {titolo_report}"), ln=True, align="L")

    pdf.set_xy(x_testo, 11.0)
    pdf.set_font("Arial", "", 8.2)
    pdf.cell(
        larg_testo,
        5.0,
        pulisci_per_pdf(f"{sottotitolo}  |  Generato: {now_roma_str('%d/%m/%Y %H:%M')}"),
        ln=True,
        align="L",
    )

    y = 25.0
    margin_x = 8.0
    larg_tot = 210 - 2 * margin_x

    n_blocchi = max(1, len(blocchi))
    gap_blocco = 2.5 if n_blocchi > 1 else 4.0
    h_disponibile = 297 - y - 6.0 - gap_blocco * (n_blocchi - 1)
    h_blocco = h_disponibile / n_blocchi

    mercati_pdf = [m for m in MERCATI_PDF_STATISTICHE if m != "Esito HT/FT"]
    n_righe_grid = 4

    for etichetta, df_sub in blocchi:
        stats, n_match = _calcola_stats_mercati(df_sub, mercati=mercati_pdf)

        pdf.set_fill_color(24, 34, 48)
        pdf.set_text_color(255, 255, 255)
        pdf.set_font("Arial", "B", 8.5)
        pdf.set_xy(margin_x, y)
        pdf.cell(larg_tot, 5.2, pulisci_per_pdf(f"  {etichetta}  ({n_match} match)"), fill=True, ln=True)

        y_grid = y + 6.2
        h_grid_area = max(30.0, h_blocco - 7.5)
        cell_h = h_grid_area / n_righe_grid
        cell_w = larg_tot / 3.0

        keys = list(stats.keys())
        for idx, market in enumerate(keys):
            r = idx // 3
            c = idx % 3
            x = margin_x + c * cell_w
            yy = y_grid + r * cell_h

            v_ok, v_tot = stats[market]
            wr = (v_ok / v_tot) if v_tot > 0 else 0.0
            is_gold = v_tot > 0 and wr >= 0.75

            if is_gold:
                pdf.set_fill_color(255, 248, 214)
                pdf.set_draw_color(212, 175, 55)
            else:
                pdf.set_fill_color(248, 250, 252)
                pdf.set_draw_color(203, 213, 225)

            pdf.rect(x + 0.5, yy + 0.4, cell_w - 1.0, max(6.0, cell_h - 1.0), "DF")

            pdf.set_xy(x + 1.8, yy + 1.0)
            pdf.set_text_color(15, 23, 42)
            pdf.set_font("Arial", "B", 7.2)
            label_txt = f"{market} [GOLD]" if is_gold else market
            pdf.cell(cell_w - 3.5, 3.2, pulisci_per_pdf(label_txt))

            pdf.set_xy(x + 1.8, yy + 4.3)
            pdf.set_font("Arial", "B", 7.8)
            val_txt = f"{wr:.1%} ({v_ok}/{v_tot})" if v_tot > 0 else "N/D"
            pdf.cell(cell_w - 3.5, 3.4, pulisci_per_pdf(val_txt))

            bar_x = x + 1.8
            bar_y = min(yy + cell_h - 2.6, yy + 8.2)
            bar_w = cell_w - 3.6
            bar_h = 1.8
            if bar_y + bar_h <= yy + cell_h - 0.8:
                pdf.set_fill_color(226, 232, 240)
                pdf.rect(bar_x, bar_y, bar_w, bar_h, "F")
                if v_tot > 0:
                    fill_w = max(0.5, bar_w * min(1.0, wr))
                    if is_gold:
                        pdf.set_fill_color(234, 179, 8)
                    else:
                        pdf.set_fill_color(59, 130, 246)
                    pdf.rect(bar_x, bar_y, fill_w, bar_h, "F")

        y += h_blocco + gap_blocco

    return pdf.output(dest="S").encode("latin-1", errors="replace")


def _mostra_blocco_statistiche(df_sub, titolo):
    if df_sub.empty:
        st.info(f"Nessun match disponibile per: **{titolo}**")
        return

    stats, n_match = _calcola_stats_mercati(df_sub)
    st.markdown(f"#### {titolo} ({n_match} match)")

    keys = list(stats.keys())
    for i in range(0, len(keys), 3):
        cols = st.columns(3)
        for j in range(3):
            if i + j < len(keys):
                market = keys[i + j]
                v = stats[market]
                if v[1] > 0:
                    wr = v[0] / v[1]
                    is_gold = wr >= 0.75
                    with cols[j]:
                        st.metric(
                            label=market,
                            value=f"{wr:.1%}",
                            delta=f"{v[0]}/{v[1]} presi",
                            delta_color="normal" if not is_gold else "off"
                        )
                        if is_gold:
                            st.markdown("🏆 **GOLD**")
                        else:
                            st.markdown("➖")

    win_rates = [v[0] / v[1] if v[1] > 0 else 0.0 for v in stats.values()]
    stati = ["GOLD" if wr >= 0.75 else "Standard" for wr in win_rates]
    chart_data = pd.DataFrame({
        "Mercato": list(stats.keys()),
        "Win Rate": win_rates,
        "Stato": stati,
    })

    chart = (
        alt.Chart(chart_data)
        .mark_bar()
        .encode(
            x=alt.X("Mercato:N", sort=list(stats.keys()), title="Mercato"),
            y=alt.Y("Win Rate:Q", scale=alt.Scale(domain=[0, 1]), title="Win Rate"),
            color=alt.Color(
                "Stato:N",
                scale=alt.Scale(domain=["GOLD", "Standard"], range=["#FFD700", "#4A90E2"]),
                legend=None,
            ),
            tooltip=[
                alt.Tooltip("Mercato:N", title="Mercato"),
                alt.Tooltip("Win Rate:Q", title="Win Rate", format=".1%"),
                alt.Tooltip("Stato:N", title="Categoria"),
            ],
        )
        .properties(height=300)
    )
    st.altair_chart(chart, use_container_width=True)


def analizza_performance_campionato(camp_filtro, solo_gold=False):
    if not os.path.exists(FILE_DB_PRONOSTICI):
        st.warning("Cronologia pronostici non trovata.")
        return

    try:
        df_cron = pd.read_csv(FILE_DB_PRONOSTICI)
        if 'League' not in df_cron.columns:
            st.error("Il database non contiene la colonna 'League'. Prova a fare una nuova analisi per rigenerare il file correttamente.")
            return

        df_v = df_cron[
            df_cron['Risultato_Reale'].notna() &
            df_cron['PT_Reale'].notna() &
            (df_cron['Risultato_Reale'].astype(str).str.strip() != "N/D") &
            (df_cron['PT_Reale'].astype(str).str.strip() != "N/D")
        ].copy()

        if solo_gold and 'Categoria' in df_v.columns:
            df_v = df_v[df_v['Categoria'] == '🏆 GOLD']
        if camp_filtro != 'TUTTI':
            df_v = df_v[df_v['League'] == camp_filtro]
        if df_v.empty:
            st.info(f"Nessun match con dati completi trovato per {camp_filtro}.")
            return

        st.success(f"Analisi completata su {len(df_v)} match per {camp_filtro}")
        st.caption("i️ MPG (Top 2) e MUG (Top 2) vengono verificati sulla coerenza tra la presenza di gol nel 1°/2° tempo e le fasce predette.")
        _mostra_blocco_statistiche(df_v, f"📊 Precisione modello: {camp_filtro}")

    except Exception as e:
        st.error(f"Errore analisi: {e}")


def analizza_performance_squadra_gold(squadra_target, solo_gold=False):
    if not os.path.exists(FILE_DB_PRONOSTICI):
        st.warning("Cronologia pronostici non trovata.")
        return

    try:
        df_cron = pd.read_csv(FILE_DB_PRONOSTICI)
        df_v = df_cron[
            df_cron['Risultato_Reale'].notna() &
            df_cron['PT_Reale'].notna() &
            (df_cron['Risultato_Reale'].astype(str).str.strip() != "N/D") &
            (df_cron['PT_Reale'].astype(str).str.strip() != "N/D")
        ].copy()

        if solo_gold and 'Categoria' in df_v.columns:
            df_v = df_v[df_v['Categoria'] == '🏆 GOLD']

        target_low = squadra_target.strip().lower()
        split_partita = df_v['Partita'].astype(str).str.split(' vs ', n=1, expand=True)
        if split_partita.shape[1] < 2:
            st.info("Formato colonna 'Partita' non valido.")
            return

        c_mask = split_partita[0].astype(str).str.strip().str.lower().str.contains(target_low, na=False)
        a_mask = split_partita[1].astype(str).str.strip().str.lower().str.contains(target_low, na=False)

        df_casa = df_v[c_mask].copy()
        df_fuori = df_v[a_mask].copy()
        df_tot = df_v[c_mask | a_mask].copy()

        if df_tot.empty:
            st.info(f"Nessun match terminato trovato per **{squadra_target}**.")
            return

        st.markdown(f"### 📊 Report Completo: **{squadra_target}**")
        _mostra_blocco_statistiche(df_tot, "🌍 Totale (Casa + Trasferta)")
        st.divider()

        col_casa, col_fuori = st.columns(2)
        with col_casa:
            _mostra_blocco_statistiche(df_casa, "🏠 Solo in Casa")
        with col_fuori:
            _mostra_blocco_statistiche(df_fuori, "✈️ Solo in Trasferta")

    except Exception as e:
        st.error(f"Errore analisi squadra: {e}")


def trova_super_squadre(soglia=0.85, min_match=2, mercato_filtro="Tutti", solo_gold=False):
    if not os.path.exists(FILE_DB_PRONOSTICI):
        st.warning("Cronologia pronostici non trovata.")
        return

    try:
        df_cron = pd.read_csv(FILE_DB_PRONOSTICI)
        df_v = df_cron[
            df_cron['Risultato_Reale'].notna() &
            df_cron['PT_Reale'].notna() &
            (df_cron['Risultato_Reale'].astype(str).str.strip() != "N/D") &
            (df_cron['PT_Reale'].astype(str).str.strip() != "N/D")
        ].copy()
        if solo_gold and 'Categoria' in df_v.columns:
            df_v = df_v[df_v['Categoria'] == '🏆 GOLD']
        if df_v.empty:
            st.info("Nessun match terminato trovato nel database.")
            return

        stats_squadre = {}
        for _, row in df_v.iterrows():
            try:
                partita = str(row['Partita'])
                if ' vs ' not in partita:
                    continue
                casa, fuori = [p.strip() for p in partita.split(' vs ', 1)]
                lega = row.get('League', 'N.D.')
                for team in [casa, fuori]:
                    if team not in stats_squadre:
                        stats_squadre[team] = {'Lega': lega, 'Stats': {k: [0, 0] for k in MERCATI_STATISTICHE}}

                h, a = map(int, str(row['Risultato_Reale']).split('-'))
                ph, pa = map(int, str(row['PT_Reale']).split('-'))
                real_1t = "1" if ph > pa else ("2" if pa > ph else "X")
                real_ft = "1" if h > a else ("2" if a > h else "X")
                real_htft = f"{real_1t}-{real_ft}"
                esiti = valuta_mercati_riga(row, h, a, ph, pa, real_htft)

                for t in [casa, fuori]:
                    for market, is_won in esiti.items():
                        stats_squadre[t]['Stats'][market][1] += 1
                        if is_won:
                            stats_squadre[t]['Stats'][market][0] += 1
            except Exception:
                continue

        risultati = []
        for team, data in stats_squadre.items():
            lega = data['Lega']
            for market, (v, t) in data['Stats'].items():
                if mercato_filtro != "Tutti" and market != mercato_filtro:
                    continue
                if t >= min_match and (v / t) >= soglia:
                    risultati.append({
                        'Squadra': team, 'Lega': lega, 'Pronostico': market,
                        'Percentuale YTD': f"{(v / t):.1%}", 'Presi/Totali': f"{v}/{t}"
                    })

        if risultati:
            df_ris = pd.DataFrame(risultati).sort_values(by=['Percentuale YTD', 'Squadra'], ascending=[False, True])
            st.success(f"🎯 Trovate {len(df_ris)} combinazioni d'oro (≥ {soglia*100:.0f}%)!")
            st.dataframe(df_ris, use_container_width=True, hide_index=True)
            csv = df_ris.to_csv(index=False).encode('utf-8')
            st.download_button("📥 Esporta Lista Super Squadre (CSV)", data=csv, file_name=f"Delphi_Super_Squadre_{mercato_filtro.replace(' ', '_').replace('/', '')}.csv", mime="text/csv", use_container_width=True)
        else:
            st.info(f"🧊 Nessuna statistica per '{mercato_filtro}' supera la soglia dell'{soglia*100:.0f}% con almeno {min_match} match giocati a referto.")
    except Exception as e:
        st.error(f"Errore generazione report: {e}")


def calcola_rho_dinamico(team_home, team_away, df_giocate):
    try:
        match_storici = df_giocate[(df_giocate['HomeTeam'] == team_home) & (df_giocate['AwayTeam'] == team_away)]
        if len(match_storici) >= 5:
            corr, _ = pearsonr(match_storici['FTHG'], match_storici['FTAG'])
            return max(-0.25, min(0.0, -abs(corr) * 0.3))
    except Exception:
        pass
    return -0.15


def calcola_tasso_zero_zero(df_giocate, squadra):
    storico = df_giocate[(df_giocate['HomeTeam'] == squadra) | (df_giocate['AwayTeam'] == squadra)]
    if len(storico) < 5:
        return 0.0
    zeri = len(storico[(storico['FTHG'] == 0) & (storico['FTAG'] == 0)])
    return round(zeri / len(storico), 2)


def esegui_analisi(nome_input, pen_h=1.0, pen_a=1.0, is_big_match=False, match_id_target=None):
    if not os.path.exists(FILE_DB_CALCIO):
        st.error("Database Calcio mancante. Aggiorna il DB")
        return None

    df = pd.read_csv(FILE_DB_CALCIO)
    df['Date'] = pd.to_datetime(df['Date'], utc=True)
    today = pd.Timestamp.now(tz='UTC').normalize()

    future_matches = df[
        (df['Status'].isin(['TIMED', 'SCHEDULED', 'LIVE', 'IN_PLAY', 'POSTPONED'])) &
        (df['HomeTeam'].str.contains(nome_input, case=False, na=False) |
         df['AwayTeam'].str.contains(nome_input, case=False, na=False)) &
        (df['Date'] >= today)
    ].sort_values(by='Date')

    if future_matches.empty:
        st.warning(f"Nessun prossimo match trovato per '{nome_input}'.")
        return None

    if match_id_target:
        match_cercato = future_matches[future_matches['ID'].astype(str) == str(match_id_target)]
        if match_cercato.empty:
            return None
        m = match_cercato.iloc[0]
    else:
        m = future_matches.iloc[0]

    dt_event_ita = m['Date'].tz_convert('Europe/Rome')
    casa, fuori = m['HomeTeam'], m['AwayTeam']
    match_id = m.get('ID', 'N/A')
    codice_lega = m['League']
    nome_lega = LEAGUE_MAP.get(codice_lega, codice_lega)

    giocate = df[df['Status'] == 'FINISHED'].copy()
    arbitro = str(m.get('Referee', 'N.D.'))
    molt_arbitro = analizza_severita_arbitro(giocate, arbitro)
    avg_g = get_avg_goals_lega(giocate, codice_lega, fallback_df=giocate)

    att_h, dif_h = get_stats(casa, True, giocate)
    att_a, dif_a = get_stats(fuori, False, giocate)

    xg_fatti_h, xg_subiti_h = ottieni_xg_understat(casa, usa_remoto=False)
    xg_fatti_a, xg_subiti_a = ottieni_xg_understat(fuori, usa_remoto=False)
    att_h, dif_h, att_a, dif_a = applica_blend_xg(
        att_h, dif_h, att_a, dif_a,
        (xg_fatti_h, xg_subiti_h), (xg_fatti_a, xg_subiti_a),
        peso_xg=0.30
    )

    xg_str_h = f"{xg_fatti_h:.2f} fatti / {xg_subiti_h:.2f} subiti (xG Cache)" if xg_fatti_h is not None else "N/D (Usa gol reali)"
    xg_str_a = f"{xg_fatti_a:.2f} fatti / {xg_subiti_a:.2f} subiti (xG Cache)" if xg_fatti_a is not None else "N/D (Usa gol reali)"

    trend_h, molt_forma_h = calcola_trend_forma(giocate, casa)
    trend_a, molt_forma_a = calcola_trend_forma(giocate, fuori)
    m_h2h_h, m_h2h_a, testo_h2h = analizza_h2h(giocate, casa, fuori)

    exp_h = (att_h * dif_a / avg_g) * molt_forma_h * (2 - molt_arbitro) * pen_h * m_h2h_h
    exp_a = (att_a * dif_h / avg_g) * molt_forma_a * (2 - molt_arbitro) * pen_a * m_h2h_a

    exp_h = max(0.20, min(4.50, float(exp_h)))
    exp_a = max(0.20, min(4.50, float(exp_a)))

    p1 = px = p2 = pu = pg = tot = 0.0
    sgf, sgc, sgo = {i: 0.0 for i in range(12)}, {i: 0.0 for i in range(6)}, {i: 0.0 for i in range(6)}
    re_fin_grezzi = []

    rho = calcola_rho_dinamico(casa, fuori, giocate)
    tasso_00_h = calcola_tasso_zero_zero(giocate, casa)
    tasso_00_a = calcola_tasso_zero_zero(giocate, fuori)
    zip_multiplier = 1.15 if (tasso_00_h >= 0.25 and tasso_00_a >= 0.25) else 1.0

    mese_match = dt_event_ita.month
    is_fine_stagione = (
        (nome_lega == 'Serie A Brasile' and mese_match in [11, 12]) or
        (nome_lega != 'Serie A Brasile' and mese_match in [4, 5])
    )

    for i in range(6):
        for j in range(6):
            prob = poisson_probability(i, exp_h) * poisson_probability(j, exp_a)
            if i == 0 and j == 0:
                prob *= max(0.0, 1.0 - exp_h * exp_a * rho) * zip_multiplier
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
            sgf[i + j] += prob
            sgc[i] += prob
            sgo[j] += prob
            re_fin_grezzi.append({'s': f"{i}-{j}", 'p': prob})

    if tot > 0:
        p1 /= tot; px /= tot; p2 /= tot; pu /= tot; pg /= tot
        for k in sgf: sgf[k] /= tot
        for k in sgc: sgc[k] /= tot
        for k in sgo: sgo[k] /= tot
        re_fin = [{'s': item['s'], 'p': item['p'] / tot} for item in re_fin_grezzi]
    else:
        re_fin = re_fin_grezzi

    eh1 = max(0.05, min(2.20, exp_h * 0.42))
    ea1 = max(0.05, min(2.20, exp_a * 0.42))

    prob_1t = {'1': 0.0, 'X': 0.0, '2': 0.0}
    re_1t_grezzi = []
    tot_ht = 0.0
    rho_ht = -0.15

    for i in range(4):
        for j in range(4):
            pb = poisson_probability(i, eh1) * poisson_probability(j, ea1)
            if i == 0 and j == 0:
                pb *= max(0.0, 1.0 - eh1 * ea1 * rho_ht)
            elif i == 0 and j == 1:
                pb *= max(0.0, 1.0 + eh1 * rho_ht)
            elif i == 1 and j == 0:
                pb *= max(0.0, 1.0 + ea1 * rho_ht)
            elif i == 1 and j == 1:
                pb *= max(0.0, 1.0 - rho_ht)
            tot_ht += pb
            re_1t_grezzi.append({'s': f"{i}-{j}", 'p': pb})
            sign = "1" if i > j else ("2" if j > i else "X")
            prob_1t[sign] += pb

    if tot_ht > 0:
        for k in prob_1t: prob_1t[k] /= tot_ht
        re_1t = [{'s': item['s'], 'p': item['p'] / tot_ht} for item in re_1t_grezzi]
    else:
        re_1t = re_1t_grezzi

    prob_ft = {'1': p1, 'X': px, '2': p2}
    pf_final_dict = {}
    cond_prob = {
        '1': {'1': 0.55, 'X': 0.40, '2': 0.05},
        'X': {'1': 0.15, 'X': 0.70, '2': 0.15},
        '2': {'1': 0.05, 'X': 0.40, '2': 0.55}
    }
    for ft in ['1', 'X', '2']:
        for ht in ['1', 'X', '2']:
            comb = f"{ht}-{ft}"
            pf_final_dict[comb] = (prob_1t[ht] * prob_ft[ft]) * cond_prob[ft][ht]

    total_pf = sum(pf_final_dict.values())
    if total_pf > 0:
        for k in pf_final_dict: pf_final_dict[k] /= total_pf

    items_htft = sorted(pf_final_dict.items(), key=lambda x: x[1], reverse=True)[:3]
    top_pf_string = ", ".join([f"{k} (Q: {stima_quota(v):.2f})" for k, v in items_htft])

    if p1 >= px and p1 >= p2:
        d_1x2 = "1"
    elif p2 >= p1 and p2 >= px:
        d_1x2 = "2"
    else:
        d_1x2 = "X"

    d_1x2_ht = max(prob_1t, key=prob_1t.get)
    p_1t_max = prob_1t[d_1x2_ht]
    d_htft = f"{d_1x2_ht}/{d_1x2}"
    p_htft_max = pf_final_dict.get(f"{d_1x2_ht}-{d_1x2}", 0.0)

    d_uo = "UNDER 2.5" if pu >= 0.5 else "OVER 2.5"
    d_gng = "GOL" if pg >= 0.5 else "NOGOL"

    dist_1t_h, dist_2t_h = analizza_pericolosita_tempi(giocate, casa)
    dist_1t_a, dist_2t_a = analizza_pericolosita_tempi(giocate, fuori)
    avg_1t = (dist_1t_h + dist_1t_a) / 2
    avg_2t = (dist_2t_h + dist_2t_a) / 2
    tempo_top = "Campionato non iniziato" if (avg_1t == 0.0 and avg_2t == 0.0) else ("1° Tempo" if avg_1t > avg_2t else "2° Tempo")

    df_minuti = carica_minuti_in_memoria(stagione="2026", squadre_coinvolte=[casa, fuori], df_giocate=giocate)
    fatica_match = controlla_fatica(df, casa, dt_event_ita.strftime("%d/%m/%Y")) or controlla_fatica(df, fuori, dt_event_ita.strftime("%d/%m/%Y"))
    mpg_mug_res = calcola_mpg_mug_da_db(
        casa, fuori, exp_h, exp_a,
        dist_1t_h, dist_2t_h, dist_1t_a, dist_2t_a,
        fatica=fatica_match, df_minuti=df_minuti
    )

    def formatta_somma_gol(valore: str, escape_html: bool = True) -> str:
        if not valore or str(valore).strip() in ("", "N/D", "nan", "None"):
            return "N/D"
        testo = str(valore).strip()
        if escape_html:
            testo = html.escape(testo)  # > diventa &gt; (sicuro in unsafe_allow_html=True)
        # Normalizza eventuali spazi o varianti del simbolo maggiore
        testo = re.sub(r">\s*(\d+)", r"&gt;\1" if escape_html else r"≥\1", testo)
        return testo
    
    def formatta_somma_con_quote(diz, limite, top_n):
        aggregato = {}
        for k, v in diz.items():
            label = str(k) if k < limite else f">{limite - 1}"
            aggregato[label] = aggregato.get(label, 0.0) + v
        items = sorted(aggregato.items(), key=lambda x: x[1], reverse=True)[:top_n]
        return ", ".join([f"{lbl} (Q: {stima_quota(prob):.2f})" for lbl, prob in items])

    # Per visualizzazione sicura in HTML / Streamlit (unsafe_allow_html=True)
    def _fmt_sgf_html(df_in) -> str:
        if isinstance(df_in, dict):
            val = df_in.get("SGF", "N/D")
            return str(val).replace(">4", "&gt;4")
        if hasattr(df_in, "columns") and "SGF" in df_in.columns:
            s = df_in["SGF"].fillna("N/D").astype(str)
            return s.str.replace(">4", "&gt;4", regex=False)
        return "N/D"


    s_html = _fmt_sgf_html(df)
    
    s_casa_html = df["SGC"].fillna("N/D").str.replace(">2", "&gt;2", regex=False)
    s_osp_html = df["SGO"].fillna("N/D").str.replace(">2", "&gt;2", regex=False)
    
    # Per etichetta compatta più leggibile (es. card o export)
    s_label = (
        df["SGF"]
        .fillna("N/D")
        .str.replace(">4", "4+", regex=False)
        .str.replace(">2", "2+", regex=False)
    )

    def formatta_re_con_quote(lista, top_n):
        items = sorted(lista, key=lambda x: x['p'], reverse=True)[:top_n]
        return ", ".join([f"{v['s']} (Q: {stima_quota(v['p']):.2f})" for v in items])

    partite_giocate_casa = len(giocate[(giocate['HomeTeam'] == casa) | (giocate['AwayTeam'] == casa)])
    partite_giocate_fuori = len(giocate[(giocate['HomeTeam'] == fuori) | (giocate['AwayTeam'] == fuori)])
    rodaggio_completato = partite_giocate_casa >= 5 and partite_giocate_fuori >= 5

    ADVICE_MAP = {
        'Bundesliga': '🏆 TOP: 1X2, U/O 2.5 e Risultati Esatti | ⛔ EVITA: Gol/NoGol',
        'La Liga': '🎯 TOP: Risultati Esatti Finali | ⛔ EVITA: 1X2',
        'Serie A': '🎯 TOP: Risultati Esatti Finali | ⛔ EVITA: 1X2',
        'Ligue 1': '⚽ TOP: U/O 2.5 e Gol/NoGol | ⛔ EVITA: 1X2',
        'Championship': '✅ Campionato solido e bilanciato su tutti i pronostici',
        'Primeira Liga': '⏱️ TOP: Risultati Esatti 1° Tempo | ⛔ EVITA: Gol/NoGol',
        'UEFA Champions League': '⚽ TOP: U/O 2.5 | ⛔ EVITA: Risultati Esatti',
        'Eredivisie': '⚽ TOP: U/O 2.5 | ⛔ EVITA: Risultati Esatti (rischio goleade)',
        'Premier League': '🛑 CAMPIONATO OSTICO: Agire solo con Fiducia altissima (>70%)'
    }

    return {
        "Data": dt_event_ita.strftime("%d/%m/%Y"),
        "Ora": dt_event_ita.strftime("%H:%M"),
        "League": nome_lega,
        "Partita": f"{casa} vs {fuori}",
        "Categoria": "🏆 GOLD" if max(p1, px, p2) >= 0.60 else "Standard",
        "Fiducia": f"{int(max(p1, px, p2) * 100)}%",
        "Affidabilità": f"{85 + int(molt_arbitro * 2)}%",
        "1X2": d_1x2, "U/O 2.5": d_uo, "G/NG": d_gng,
        "SGF": formatta_somma_con_quote(sgf, 5, 3),
        "SGC": formatta_somma_con_quote(sgc, 3, 2),
        "SGO": formatta_somma_con_quote(sgo, 3, 2),
        "Top 6 RE Finali": formatta_re_con_quote(re_fin, 6),
        "Top 3 RE 1°T": formatta_re_con_quote(re_1t, 3),
        "Top 3 HT/FT": top_pf_string,
        "MPG Top 2": mpg_mug_res["mpg_top2"],
        "MUG Top 2": mpg_mug_res["mug_top2"],
        "Match_ID": match_id, "Risultato_Reale": "N/D", "PT_Reale": "N/D",
        "p1": p1, "px": px, "p2": p2, "pu": pu, "pg": pg,
        "dist_1t_h": dist_1t_h, "dist_2t_h": dist_2t_h,
        "dist_1t_a": dist_1t_a, "dist_2t_a": dist_2t_a, "tempo_top": tempo_top,
        "casa_nome": casa, "fuori_nome": fuori, "lg": calcola_late_goal_index(casa, fuori),
        "arbitro": arbitro, "molt_arbitro": molt_arbitro,
        "Trend_Casa": trend_h, "Trend_Fuori": trend_a,
        "Forma_H": molt_forma_h, "Forma_A": molt_forma_a,
        "testo_h2h": testo_h2h,
        "is_big_match": is_big_match,
        "logo_casa": m.get('HomeCrest') if 'HomeCrest' in m else None,
        "logo_fuori": m.get('AwayCrest') if 'AwayCrest' in m else None,
        "rodaggio_completato": rodaggio_completato,
        "market_advice": ADVICE_MAP.get(nome_lega, "Dati neutri per questo campionato."),
        "is_fine_stagione": is_fine_stagione,
        "1X2 1°T": d_1x2_ht, "Esito HT/FT": d_htft,
        "p_1t_max": p_1t_max, "p_htft_max": p_htft_max,
        "xg_casa": xg_str_h, "xg_fuori": xg_str_a,
        "raw_re_fin": re_fin, "raw_re_1t": re_1t, "raw_htft": pf_final_dict,
        "raw_sgf": sgf, "raw_sgc": sgc, "raw_sgo": sgo,
        "mpg_top3": mpg_mug_res["mpg_top3"], "mug_top3": mpg_mug_res["mug_top3"],
        "fonte_minuti": mpg_mug_res["fonte_minuti"],
        "media_mpg_str": mpg_mug_res["media_mpg_str"], "media_mug_str": mpg_mug_res["media_mug_str"],
        "raw_mpg": mpg_mug_res["mpg_raw"], "raw_mug": mpg_mug_res["mug_raw"]
    }


def estrai_top_10_europa(giorni_anticipo=5, top_n=15):
    if not os.path.exists(FILE_DB_CALCIO):
        return []
    df = pd.read_csv(FILE_DB_CALCIO)
    if df.empty or 'League' not in df.columns:
        return []
    df['Date'] = pd.to_datetime(df['Date'], utc=True)
    today = pd.Timestamp.now(tz='UTC').normalize()
    limite = today + pd.Timedelta(days=giorni_anticipo)

    matches_eu = df[
        (df['League'].isin(LEGHE_EUROPEE)) &
        (df['Status'].isin(['TIMED', 'SCHEDULED'])) &
        (df['Date'].dt.normalize() >= today) &
        (df['Date'].dt.normalize() <= limite)
    ].sort_values(by='Date')
    if matches_eu.empty:
        return []

    giocate = df[df['Status'] == 'FINISHED'].copy()
    squadre_eu = sorted(set(matches_eu['HomeTeam'].dropna()).union(set(matches_eu['AwayTeam'].dropna())))
    df_minuti = carica_minuti_in_memoria(stagione="2026", squadre_coinvolte=squadre_eu, df_giocate=giocate)
    migliori_per_squadra = {}

    for _, m in matches_eu.iterrows():
        casa, fuori = m['HomeTeam'], m['AwayTeam']
        nome_lega = LEAGUE_MAP.get(m['League'], m['League'])
        dt_ita = m['Date'].tz_convert('Europe/Rome')

        att_h, dif_h = get_stats(casa, True, giocate)
        att_a, dif_a = get_stats(fuori, False, giocate)

        xg_fatti_h, xg_subiti_h = ottieni_xg_understat(casa, usa_remoto=False)
        xg_fatti_a, xg_subiti_a = ottieni_xg_understat(fuori, usa_remoto=False)
        att_h, dif_h, att_a, dif_a = applica_blend_xg(
            att_h, dif_h, att_a, dif_a,
            (xg_fatti_h, xg_subiti_h), (xg_fatti_a, xg_subiti_a),
            peso_xg=0.30
        )

        _, molt_h = calcola_trend_forma(giocate, casa)
        _, molt_a = calcola_trend_forma(giocate, fuori)
        m_h2h_h, m_h2h_a, _ = analizza_h2h(giocate, casa, fuori)
        molt_arb = analizza_severita_arbitro(giocate, str(m.get('Referee', 'N.D.')))
        avg_g = get_avg_goals_lega(giocate, m['League'], fallback_df=giocate)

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
                if i > j: p1 += prob
                elif i == j: px += prob
                else: p2 += prob
                if i + j < 2.5: pu += prob
                if i > 0 and j > 0: pg += prob
                sgc[i] += prob
                sgo[j] += prob

        if tot <= 0:
            continue
        p1 /= tot; px /= tot; p2 /= tot; pu /= tot; pg /= tot
        p_over = max(0.0, 1.0 - pu)
        p_nogol = max(0.0, 1.0 - pg)
        p_sgc_gt2 = sum(v / tot for k, v in sgc.items() if k > 2)
        p_sgo_gt2 = sum(v / tot for k, v in sgo.items() if k > 2)

        d_1t_h, d_2t_h = analizza_pericolosita_tempi(giocate, casa)
        d_1t_a, d_2t_a = analizza_pericolosita_tempi(giocate, fuori)
        fatica_r = controlla_fatica(df, casa, dt_ita.strftime("%d/%m/%Y")) or controlla_fatica(df, fuori, dt_ita.strftime("%d/%m/%Y"))
        mpg_mug_r = calcola_mpg_mug_da_db(casa, fuori, exp_h, exp_a, d_1t_h, d_2t_h, d_1t_a, d_2t_a, fatica=fatica_r, df_minuti=df_minuti)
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
            "#": idx, "Squadra": item["Squadra"], "Pronostico": item["Pronostico"],
            "Probabilità": item["Probabilità"], "Quota Stimata": item["Quota Stimata"],
            "Partita": item["Partita"], "Lega": item["Lega"], "Data": item["Data"], "Ora": item["Ora"],
        }
        for idx, item in enumerate(ordinati, start=1)
    ]


def scansiona_segnali_gold(giorni_anticipo=3):
    if not os.path.exists(FILE_DB_CALCIO):
        return []
    df = pd.read_csv(FILE_DB_CALCIO)
    df['Date'] = pd.to_datetime(df['Date'], utc=True)
    today = pd.Timestamp.now(tz='UTC').normalize()
    limite_futuro = today + pd.Timedelta(days=giorni_anticipo)

    camp_gold = ['BL1', 'SA', 'PD', 'ELC', 'FL1', 'PPL']
    matches_target = df[
        (df['League'].isin(camp_gold)) &
        (df['Status'].isin(['TIMED', 'SCHEDULED'])) &
        (df['Date'].dt.normalize() >= today) &
        (df['Date'].dt.normalize() <= limite_futuro)
    ]
    if matches_target.empty:
        return []

    giocate = df[df['Status'] == 'FINISHED'].copy()
    squadre_radar = sorted(set(matches_target['HomeTeam'].dropna()).union(set(matches_target['AwayTeam'].dropna())))
    df_minuti = carica_minuti_in_memoria(stagione="2026", squadre_coinvolte=squadre_radar, df_giocate=giocate)
    segnali = []

    for _, m in matches_target.iterrows():
        casa, fuori = m['HomeTeam'], m['AwayTeam']
        nome_lega_radar = LEAGUE_MAP.get(m['League'], m['League'])
        avg_g = get_avg_goals_lega(giocate, m['League'], fallback_df=giocate)

        att_h, dif_h = get_stats(casa, True, giocate)
        att_a, dif_a = get_stats(fuori, False, giocate)

        xg_fatti_h, xg_subiti_h = ottieni_xg_understat(casa, usa_remoto=False)
        xg_fatti_a, xg_subiti_a = ottieni_xg_understat(fuori, usa_remoto=False)
        att_h, dif_h, att_a, dif_a = applica_blend_xg(
            att_h, dif_h, att_a, dif_a,
            (xg_fatti_h, xg_subiti_h), (xg_fatti_a, xg_subiti_a),
            peso_xg=0.30
        )

        _, molt_h = calcola_trend_forma(giocate, casa)
        _, molt_a = calcola_trend_forma(giocate, fuori)
        m_h2h_h, m_h2h_a, _ = analizza_h2h(giocate, casa, fuori)
        molt_arb = analizza_severita_arbitro(giocate, str(m.get('Referee', 'N.D.')))

        exp_h = (att_h * dif_a / avg_g) * molt_h * (2 - molt_arb) * m_h2h_h
        exp_a = (att_a * dif_h / avg_g) * molt_a * (2 - molt_arb) * m_h2h_a

        p1 = px = p2 = tot = 0.0
        re_fin_grezzi = []
        rho = calcola_rho_dinamico(casa, fuori, giocate)
        data_ora_ita = m['Date'].tz_convert('Europe/Rome')
        mese_match = data_ora_ita.month
        penalita_fine_stagione = 0.05 if (
            (nome_lega_radar == 'Serie A Brasile' and mese_match in [11, 12]) or
            (nome_lega_radar != 'Serie A Brasile' and mese_match in [4, 5])
        ) else 0.0

        for i in range(6):
            for j in range(6):
                prob = poisson_probability(i, exp_h) * poisson_probability(j, exp_a)
                if i == 0 and j == 0: prob *= max(0.0, 1.0 - exp_h * exp_a * rho)
                elif i == 0 and j == 1: prob *= max(0.0, 1.0 + exp_h * rho)
                elif i == 1 and j == 0: prob *= max(0.0, 1.0 + exp_a * rho)
                elif i == 1 and j == 1: prob *= max(0.0, 1.0 - rho)
                tot += prob
                if i > j: p1 += prob
                elif i == j: px += prob
                else: p2 += prob
                re_fin_grezzi.append({'s': f"{i}-{j}", 'p': prob})

        if tot > 0:
            p1 /= tot; px /= tot; p2 /= tot
            re_fin = [{'s': item['s'], 'p': item['p'] / tot} for item in re_fin_grezzi]
        else:
            re_fin = re_fin_grezzi

        fiducia_max = max(p1, px, p2) - penalita_fine_stagione
        if fiducia_max >= 0.85:
            top_6_re = sorted(re_fin, key=lambda x: x['p'], reverse=True)[:6]
            stringa_re = ", ".join([f"{v['s']} (Q: {stima_quota(v['p']):.2f})" for v in top_6_re])
            d_1t_h, d_2t_h = analizza_pericolosita_tempi(giocate, casa)
            d_1t_a, d_2t_a = analizza_pericolosita_tempi(giocate, fuori)
            fatica_r = controlla_fatica(df, casa, data_ora_ita.strftime("%d/%m/%Y")) or controlla_fatica(df, fuori, data_ora_ita.strftime("%d/%m/%Y"))
            mpg_mug_r = calcola_mpg_mug_da_db(casa, fuori, exp_h, exp_a, d_1t_h, d_2t_h, d_1t_a, d_2t_a, fatica=fatica_r, df_minuti=df_minuti)
            segnali.append({
                'Data': data_ora_ita.strftime("%d/%m"), 'Ora': data_ora_ita.strftime("%H:%M"),
                'Lega': nome_lega_radar, 'Partita': f"{casa} vs {fuori}",
                'Fiducia': f"{int(fiducia_max * 100)}%",
                'Top 2 MPG': mpg_mug_r["mpg_top2"], 'Top 2 MUG': mpg_mug_r["mug_top2"],
                'Top 6 RE': stringa_re
            })

    return sorted(segnali, key=lambda x: (x['Data'], x['Ora']))


def highlight_winners(row):
    colors = [''] * len(row)
    if row.get('Risultato_Reale') == "N/D" or pd.isna(row.get('Risultato_Reale')):
        return colors
    try:
        h, a = map(int, str(row['Risultato_Reale']).split('-'))
        ph, pa = map(int, str(row['PT_Reale']).split('-'))
        real_1t_sign = "1" if ph > pa else ("2" if pa > ph else "X")
        real_ft_sign = "1" if h > a else ("2" if a > h else "X")
        real_htft = f"{real_1t_sign}-{real_ft_sign}"
        green = 'background-color: #d4edda; color: #155724; font-weight: bold'
        cols_list = list(row.index)
        checks = [
            ('1X2', lambda: check_1x2(row['1X2'], h, a)),
            ('1X2 1°T', lambda: check_1x2(row.get('1X2 1°T', 'N/D'), ph, pa)),
            ('Esito HT/FT', lambda: str(row.get('Esito HT/FT', 'N/D')).replace("/", "-") == real_htft),
            ('U/O 2.5', lambda: check_uo(row['U/O 2.5'], h, a)),
            ('G/NG', lambda: check_gng(row['G/NG'], h, a)),
            ('SGF', lambda: check_in_list(row['SGF'], h + a)),
            ('SGC', lambda: check_in_list(row['SGC'], h)),
            ('SGO', lambda: check_in_list(row['SGO'], a)),
            ('Top 6 RE Finali', lambda: check_in_list(row['Top 6 RE Finali'], row['Risultato_Reale'])),
            ('Top 3 RE 1°T', lambda: check_in_list(row['Top 3 RE 1°T'], f"{ph}-{pa}")),
            ('Top 3 HT/FT', lambda: check_in_list(row['Top 3 HT/FT'], real_htft)),
            ('MPG Top 2', lambda: check_mpg_top2(row.get('MPG Top 2', 'N/D'), h, a, ph, pa)),
            ('MUG Top 2', lambda: check_mug_top2(row.get('MUG Top 2', 'N/D'), h, a, ph, pa))
        ]
        for col_name, condition_func in checks:
            if col_name in cols_list and condition_func():
                colors[cols_list.index(col_name)] = green
    except Exception:
        pass
    return colors


# --- 7. MAIN ---
tab1, tab2, tab3, tab4 = st.tabs(["🎯 **Analisi**", "📜 **Cronologia**", "📊 **Statistiche**", "⚙️ **Database**"])

with tab1:
    st.header("🚀 Radar Segnali Gold")
    st.info("Solo Bundesliga, Serie A, La Liga, Championship Inglese, Ligue 1 e Primeira Liga")

    col_t, col_s = st.columns([1, 2])
    with col_t:
        radar_attivo = st.toggle("Attiva scansione radar", key="radar_toggle")
    with col_s:
        giorni_radar = st.slider("Quanti giorni in anticipo vuoi scansionare?", min_value=1, max_value=7, value=3)

    if radar_attivo:
        with st.spinner(f"Scansione matematica dei prossimi {giorni_radar} giorni in corso..."):
            segnali_trovati = scansiona_segnali_gold(giorni_radar)
        if segnali_trovati:
            st.success(f"🎯 Trovate {len(segnali_trovati)} opportunità ad altissima affidabilità nei prossimi {giorni_radar} giorni!")
            df_segnali = pd.DataFrame(segnali_trovati)
            st.dataframe(df_segnali, use_container_width=True, hide_index=True)
            csv_segnali = df_segnali.to_csv(index=False).encode('utf-8')
            data_creazione = date.today().strftime("%Y-%m-%d")
            nome_file_export = f"Delphi_Gold_{data_creazione}_Prossimi_{giorni_radar}gg.csv"
            st.download_button(
                label="📥 Esporta Segnali (CSV)", data=csv_segnali,
                file_name=nome_file_export, mime="text/csv", use_container_width=True
            )
        else:
            st.info(f"🧊 Il palinsesto dei prossimi {giorni_radar} giorni non presenta match >85% nei campionati Gold.")

    st.divider()
    st.subheader("🌍 Top 15 Europa (Pronostici Più Probabili)")
    st.caption("Seleziona i 15 pronostici più probabili tra le squadre europee in programma nei prossimi giorni.")
    col_eu1, col_eu2 = st.columns([1, 2])
    with col_eu1:
        giorni_top15_eu = st.slider("Finestra temporale Top 15 Europa (giorni)", min_value=1, max_value=10, value=5, key="top15_eu_giorni")
    with col_eu2:
        st.write("")
        st.write("")
        if st.button("🏆 Top 15 Europa (Pronostici Più Probabili)", type="primary", use_container_width=True):
            with st.spinner("Calcolo pronostici più probabili per le squadre d'Europa..."):
                st.session_state["top_15_europa_risultati"] = estrai_top_10_europa(giorni_anticipo=giorni_top15_eu, top_n=15)

    if "top_15_europa_risultati" in st.session_state:
        top15_eu = st.session_state["top_15_europa_risultati"]
        if top15_eu:
            df_top15_eu = pd.DataFrame(top15_eu)
            st.dataframe(df_top15_eu, use_container_width=True, hide_index=True)
            st.download_button(
                label="📥 Esporta Top 15 Europa (CSV)",
                data=df_top15_eu.to_csv(index=False).encode('utf-8'),
                file_name=f"Delphi_Top15_Europa_{date.today()}.csv",
                mime="text/csv", use_container_width=True
            )
        else:
            st.info("Nessun match europeo trovato nella finestra selezionata. Aggiorna il DB Calcio o amplia i giorni.")

    st.divider()
    st.header("🎯 Analisi Singolo Match")
    sq = st.text_input("🔍 Inserisci Squadra")

    if 'dati_acquisiti' not in st.session_state: st.session_state['dati_acquisiti'] = False
    if 'squadra_precedente' not in st.session_state: st.session_state['squadra_precedente'] = ""

    if sq != st.session_state['squadra_precedente']:
        st.session_state['dati_acquisiti'] = False
        st.session_state['pronostico_corrente'] = None
        st.session_state['squadra_precedente'] = sq

    if sq and not st.session_state.get('dati_acquisiti', False):
        if st.button("📊 Acquisisci dati della partita", use_container_width=True):
            d_temp = esegui_analisi(sq)
            if d_temp:
                st.session_state['dati_temp'] = d_temp
                st.session_state['dati_acquisiti'] = True
                st.rerun()
            else:
                st.error("Squadra non trovata.")

    if st.session_state.get('dati_acquisiti'):
        d = st.session_state['dati_temp']
        st.success(f"✅ Dati acquisiti per {d['Partita']}")
        search_query = f"**Formazione {sq} nella partita del {d['Data']}**"
        google_news_url = f"https://www.google.com/search?q={search_query.replace(' ', '+')}&tbm=nws"
        st.markdown(f"👉 [**Controlla Formazione e Assenti per il {d['Data']}**]({google_news_url})")

        st.divider()
        st.info("Regola la potenza offensiva se mancano giocatori chiave")
        col_p1, col_p2 = st.columns(2)
        with col_p1:
            pen_h = st.select_slider("**Potenza Attacco Squadra Casa**", options=[0.7, 0.75, 0.8, 0.85, 0.9, 0.95, 1.0], value=1.0)
            is_big_match = st.toggle("🔥🔥🔥 Filtro Big Match/Derby 🔥🔥🔥")
        with col_p2:
            pen_a = st.select_slider("**Potenza Attacco Squadra Ospite**", options=[0.7, 0.75, 0.8, 0.85, 0.9, 0.95, 1.0], value=1.0)

        if st.button("🎯 Genera Pronostico", type="primary", use_container_width=True):
            st.session_state['pronostico_corrente'] = esegui_analisi(sq, pen_h, pen_a, is_big_match)
            st.rerun()

        if st.session_state.get('pronostico_corrente'):
            d = st.session_state['pronostico_corrente']
            df_calcio = pd.read_csv(FILE_DB_CALCIO)
            casa_nome, fuori_nome = d['casa_nome'], d['fuori_nome']

            col_logo_casa, col_logo_fuori, _ = st.columns([1, 1, 3])
            with col_logo_casa:
                if d.get('logo_casa'):
                    st.image(d['logo_casa'], width=120)
            with col_logo_fuori:
                if d.get('logo_fuori'):
                    st.image(d['logo_fuori'], width=120)

            st.header(f"🏟️ **{d['Partita']}**")
            st.subheader(f"🏆 Lega: {d.get('League', 'N.D.')}")
            st.subheader(f"📅 Data: {d['Data']} ore {d['Ora']}")

            if d.get('is_big_match'):
                st.warning("🛡️ **Filtro Big Match Attivo**: probabile partita molto tattica")
            if d.get('is_fine_stagione'):
                st.error("🌪️ **ALLERTA FINE STAGIONE:** Rush finale di campionato. La lotta per la salvezza o per il titolo altera pesantemente le statistiche pure.")
            if not d.get('rodaggio_completato', True):
                st.error("⚠️ **ATTENZIONE: Campionato in fase iniziale.** Le squadre non hanno ancora disputato 5 partite. I pronostici potrebbero essere instabili.")

            st.info(f"🧠 **Insight Delphi:** {d.get('market_advice', '')}")
            fiducia_val = int(d['Fiducia'].replace('%', ''))
            if fiducia_val >= 60:
                st.success(f"🔥 **FIDUCIA ALTA ({fiducia_val}%)**: Ottima affidabilità per 1X2 e Risultati Esatti.")
            elif fiducia_val < 50:
                st.warning(f"🧊 **Fiducia Bassa ({fiducia_val}%)**: Match altamente imprevedibile. Valutare solo U/O 2.5 o NoBet.")

            c_trend1, c_trend2 = st.columns(2)
            with c_trend1:
                st.markdown(f"**Forma {casa_nome}:** {d['Trend_Casa']}")
                st.caption(f"Incidenza: {d['Forma_H']}x")
                st.caption(f"🎯 xG: {d.get('xg_casa', 'N/D')}")
            with c_trend2:
                st.markdown(f"**Forma {fuori_nome}:** {d['Trend_Fuori']}")
                st.caption(f"Incidenza: {d['Forma_A']}x")
                st.caption(f"🎯 xG: {d.get('xg_fuori', 'N/D')}")

            if d.get('testo_h2h'):
                st.caption(f"🔁 H2H: {d['testo_h2h']}")

            fatica_casa = controlla_fatica(df_calcio, casa_nome, d['Data'])
            fatica_fuori = controlla_fatica(df_calcio, fuori_nome, d['Data'])
            if fatica_casa or fatica_fuori:
                st.markdown("---")
                st.markdown("🏃‍♂️ **Allerta Stanchezza**")
                c_fat1, c_fat2 = st.columns(2)
                with c_fat1:
                    if fatica_casa: st.error(f"⚠️ **{casa_nome} ha giocato meno di 72h fa!**")
                with c_fat2:
                    if fatica_fuori: st.error(f"⚠️ **{fuori_nome} ha giocato meno di 72h fa!**")

            st.divider()
            c_inf1, c_inf2 = st.columns(2)
            with c_inf1: st.info(f"👮 **Arbitro**: {d.get('arbitro', 'N.D.')}  |  **Impatto**: {d.get('molt_arbitro', 1.0)}x")
            with c_inf2: st.info(f"⏳ **Gol nel finale: {d['lg']:.2f}**")
            if d['lg'] > 1.2:
                st.error("🔥🔥🔥 **POSSIBILE GOL NEL FINALE (80+ MINUTO)**")

            st.divider()
            st.subheader("⏱️ Analisi Tempi (Distribuzione Gol)")
            ct1, ct2 = st.columns(2)
            with ct1:
                st.write(f"**{casa_nome}**")
                st.progress(d['dist_1t_h'] / 100, text=f"1° Tempo: {d['dist_1t_h']}%")
                st.progress(d['dist_2t_h'] / 100, text=f"2° Tempo: {d['dist_2t_h']}%")
            with ct2:
                st.write(f"**{fuori_nome}**")
                st.progress(d['dist_1t_a'] / 100, text=f"1° Tempo: {d['dist_1t_a']}%")
                st.progress(d['dist_2t_a'] / 100, text=f"2° Tempo: {d['dist_2t_a']}%")
            st.info(f"💡 **Tendenza**: Il tempo con più gol è il **{d['tempo_top']}**")

            st.divider()
            st.subheader("🏁 Esito Finale 1X2")
            c1, cx, c2 = st.columns(3)
            with c1: st.success(f"**ESITO 1:** \n 📈 Prob: {d['p1']:.1%}\n 💰 Quota: {stima_quota(d['p1'])}")
            with cx: st.success(f"**ESITO X:** \n 📈 Prob: {d['px']:.1%}\n 💰 Quota: {stima_quota(d['px'])}")
            with c2: st.success(f"**ESITO 2:** \n 📈 Prob: {d['p2']:.1%}\n 💰 Quota: {stima_quota(d['p2'])}")

            st.divider()
            st.subheader("⏱️ Pronostici 1° Tempo e Parziale/Finale")
            c_1t, c_htft = st.columns(2)
            with c_1t: st.info(f"**ESITO 1X2 (1° TEMPO): {d['1X2 1°T']}**\n\n📈 Probabilità: {d['p_1t_max']:.1%} | 💰 Quota: {stima_quota(d['p_1t_max'])}")
            with c_htft: st.info(f"**PARZIALE/FINALE: {d['Esito HT/FT']}**\n\n📈 Probabilità: {d['p_htft_max']:.1%} | 💰 Quota: {stima_quota(d['p_htft_max'])}")

            st.divider()
            st.subheader("⚔️ Under/Over 2,5 & Gol/NoGol")
            col_uo, col_gng = st.columns(2)
            p_over, p_nogol = 1 - d['pu'], 1 - d['pg']
            with col_uo: st.warning(f"**UNDER 2.5:** 📈 Prob: {d['pu']:.1%}\n 💰 Quota: {stima_quota(d['pu'])}\n\n**OVER 2.5:** 📈 Prob: {p_over:.1%}\n 💰 Quota: {stima_quota(p_over)}")
            with col_gng: st.warning(f"**GOL:** 📈 Prob: {d['pg']:.1%} 💰 Quota: {stima_quota(d['pg'])}\n\n**NOGOL:** 📈 Prob: {p_nogol:.1%} 💰 Quota: {stima_quota(p_nogol)}")

            st.divider()
            st.subheader("⚽ Analisi Somma Gol")
            cr1, cr2, cr3 = st.columns(3)
            with cr1: st.error(f"🎯 **SOMMA GOL FINALE (Top 3)**\n\n{d['SGF']}")
            with cr2: st.error(f"🏠 **SOMMA GOL CASA (Top 2)**\n\n{d['SGC']}")
            with cr3: st.error(f"🚀 **SOMMA GOL OSPITE (Top 2)**\n\n{d['SGO']}")

            st.divider()
            st.subheader("🎯 Risultati Esatti")
            cfe1, cfe2 = st.columns([7, 5])
            with cfe1: st.success(f"🏁 **RE FINALI (Top 6)**\n\n{d['Top 6 RE Finali']}")
            with cfe2: st.success(f"⏱️ **RE 1° TEMPO (Top 3)**\n\n{d['Top 3 RE 1°T']}")

            st.info(f"🔀 **TOP 3 PARZIALE/FINALE (HT/FT)**\n\n{d.get('Top 3 HT/FT', 'N.D.')}")

            st.divider()
            st.subheader("⏱️ Minuto Primo Gol (MPG) & Minuto Ultimo Gol (MUG)")
            st.caption(f"Fonte dati: **{d.get('fonte_minuti', 'Stima Modello')}** | Media storica MPG: **{d.get('media_mpg_str', 'N.D.')}** | Media storica MUG: **{d.get('media_mug_str', 'N.D.')}**")
            c_mpg, c_mug = st.columns(2)
            with c_mpg: st.info(f"⚡ **MPG - MINUTO PRIMO GOL (Top 2 Fasce)**\n\n{d.get('MPG Top 2', 'N.D.')}")
            with c_mug: st.info(f"🏁 **MUG - MINUTO ULTIMO GOL (Top 2 Fasce)**\n\n{d.get('MUG Top 2', 'N.D.')}")

            st.divider()
            st.subheader("🧮 Calcolatore Criterio di Kelly (Value Bet)")
            st.info("Inserisci la quota reale proposta dal tuo bookmaker per verificare se c'è margine di profitto (Value Bet) e quanta percentuale del tuo bankroll investire.")
            kelly_options = {
                "1X2 - Segno 1": d['p1'], "1X2 - Segno X": d['px'], "1X2 - Segno 2": d['p2'],
                "Over 2.5": 1 - d['pu'], "Under 2.5": d['pu'], "Gol": d['pg'], "NoGol": 1 - d['pg']
            }
            for item in sorted(d.get('raw_re_fin', []), key=lambda x: x['p'], reverse=True)[:6]:
                kelly_options[f"Risultato Esatto {item['s']}"] = item['p']
            for item in sorted(d.get('raw_re_1t', []), key=lambda x: x['p'], reverse=True)[:3]:
                kelly_options[f"Risultato 1° Tempo {item['s']}"] = item['p']
            for k, v in sorted(d.get('raw_htft', {}).items(), key=lambda x: x[1], reverse=True)[:3]:
                kelly_options[f"Parziale/Finale {k.replace('-', '/')}"] = v
            for k, v in sorted(d.get('raw_sgf', {}).items(), key=lambda x: x[1], reverse=True)[:3]:
                label = f"Somma Gol Finale {k}" if k < 5 else "Somma Gol Finale >4"
                if label not in kelly_options:
                    kelly_options[label] = v
            for k, v in sorted(d.get('raw_sgc', {}).items(), key=lambda x: x[1], reverse=True)[:2]:
                label = f"Somma Gol Casa {k}" if k < 3 else "Somma Gol Casa >2"
                if label not in kelly_options:
                    kelly_options[label] = v
            for k, v in sorted(d.get('raw_sgo', {}).items(), key=lambda x: x[1], reverse=True)[:2]:
                label = f"Somma Gol Ospite {k}" if k < 3 else "Somma Gol Ospite >2"
                if label not in kelly_options:
                    kelly_options[label] = v
            for k, v in sorted(d.get('raw_mpg', {}).items(), key=lambda x: x[1], reverse=True)[:2]:
                kelly_options[f"MPG (Primo Gol) {k}"] = v
            for k, v in sorted(d.get('raw_mug', {}).items(), key=lambda x: x[1], reverse=True)[:2]:
                kelly_options[f"MUG (Ultimo Gol) {k}"] = v

            col_k1, col_k2, col_k3 = st.columns(3)
            with col_k1: mercato_scelto = st.selectbox("Seleziona Mercato", list(kelly_options.keys()), key="kelly_mercato")
            with col_k2: quota_reale = st.number_input("Quota Reale Bookmaker", min_value=1.01, max_value=200.0, value=2.00, step=0.05, key="kelly_quota")
            with col_k3:
                prob_mappata = kelly_options[mercato_scelto]
                ev = (prob_mappata * quota_reale) - 1.0
                pct_kelly = calcola_criterio_kelly(prob_mappata, quota_reale, frazione=0.25)
                st.write("")
                st.write("")
                if ev > 0:
                    st.success(f"✅ **VALUE BET!** (EV: +{ev*100:.1f}%)")
                    st.metric("Puntata Consigliata", f"{pct_kelly}% del Bankroll")
                else:
                    st.warning(f"❌ **NO VALUE** (EV: {ev*100:.1f}%)")
                    st.metric("Puntata Consigliata", "0.0% (Salta)")

            if st.button("💾 Salva in Cronologia", use_container_width=True):
                d['Fatica'] = "SÌ" if (fatica_casa or fatica_fuori) else "NO"
                if salva_completo_in_locale(d):
                    st.toast("Salvato con successo!", icon="✅")
                    time.sleep(1)
                    st.rerun()

            try:
                pdf_bytes = genera_pdf_pronostico(d)
                st.download_button(
                    label="🖨️ Scarica PDF per Stampa", data=pdf_bytes,
                    file_name=f"Delphi_Report_{d['Partita'].replace(' ', '_')}.pdf",
                    mime="application/pdf", use_container_width=True
                )
            except Exception as e:
                st.error(f"Errore nella creazione del PDF: {e}")

with tab2:
    st.header("📜 Cronologia")
    mostra_tabella = False
    df_cronologia = pd.DataFrame()

    if os.path.exists(FILE_DB_PRONOSTICI):
        try:
            df_cronologia = pd.read_csv(FILE_DB_PRONOSTICI)
            if not df_cronologia.empty:
                mostra_tabella = True
                df_cronologia = df_cronologia.drop_duplicates(subset=['Data', 'Partita'], keep='last')
        except Exception:
            st.error("Il file della cronologia sembra corrotto.")

    if mostra_tabella:
        csv_data = df_cronologia.to_csv(index=False).encode('utf-8')
        col_down, col_msg = st.columns([1, 2])
        with col_down:
            st.download_button(
                label="📥 Salva Pronostici", data=csv_data,
                file_name=f"pronostici_backup_{date.today()}.csv",
                mime='text/csv', use_container_width=True,
                help="Salva questo file su 'File' o iCloud Drive per non perderlo"
            )
        with col_msg:
            st.caption("💡 Su iPhone/iPad: dopo il download scegli **'Salva su File'** per metterlo su iCloud.")

        st.divider()
        date_disponibili = ["Tutte"] + sorted(df_cronologia['Data'].unique(), reverse=True)
        col_filt, col_agg = st.columns([3, 1])
        with col_filt: data_scelta = st.selectbox("📅 Filtra per data:", date_disponibili)
        with col_agg:
            st.write("")
            st.write("")
            if st.button("🔄 Verifica i pronostici", use_container_width=True):
                with st.spinner("Aggiornamento..."):
                    aggiorna_risultati_pronostici()
                    st.rerun()

        df_da_mostrare = df_cronologia if data_scelta == "Tutte" else df_cronologia[df_cronologia['Data'] == data_scelta]
        st.dataframe(df_da_mostrare.style.apply(highlight_winners, axis=1), use_container_width=True, hide_index=True)
    else:
        st.info("📭 Nessun dato in cronologia.")

    st.divider()
    st.subheader("☁️ Ripristina Backup")
    if st.button("⏪ Ripristina Ultimo Backup Automatico", use_container_width=True):
        ok, msg = ripristina_ultimo_backup()
        if ok:
            st.success(f"✅ {msg}")
            time.sleep(1.2)
            st.rerun()
        else:
            st.warning(msg)

    with st.expander("Carica un file CSV precedente (da iCloud o Locale)"):
        uploaded_file = st.file_uploader("Trascina qui il file o clicca per cercare", type=["csv"])
        if uploaded_file is not None:
            try:
                df_uploaded = pd.read_csv(uploaded_file)
                if 'Partita' in df_uploaded.columns and '1X2' in df_uploaded.columns:
                    if st.button("🔥 Conferma e Sovrascrivi Cronologia attuale"):
                        df_uploaded.to_csv(FILE_DB_PRONOSTICI, index=False)
                        st.success("✅ Database ripristinato con successo!")
                        time.sleep(1.5)
                        st.rerun()
                else:
                    st.error("Il file caricato non sembra un backup valido di Delphi.")
            except Exception as e:
                st.error(f"Errore nel caricamento: {e}")

    with st.expander("🗑️ Zona Pericolo: Cancella tutto"):
        st.warning("Vuoi cancellare tutta la cronologia attuale?")
        if st.button("🔥 Cancella definitivamente"):
            if os.path.exists(FILE_DB_PRONOSTICI):
                os.remove(FILE_DB_PRONOSTICI)
                st.rerun()

with tab3:
    st.header("📊 Performance Delphi")
    toggle_gold = st.toggle("🏆 Isola solo Segnali GOLD (Fiducia ≥ 85%)", value=False)

    st.subheader("🌍 Analisi per Campionato")
    opzioni_camp = ['TUTTI', 'Serie A', 'Premier League', 'Championship', 'La Liga', 'Bundesliga', 'Ligue 1', 'Primeira Liga', 'Eredivisie', 'Champions League', 'Nations League', 'Brasileirao Betano']
    scelta_camp = st.selectbox("Seleziona Campionato:", opzioni_camp, index=0)

    if st.button("Analizza Campionato", type="primary"):
        analizza_performance_campionato(scelta_camp, solo_gold=toggle_gold)
        if os.path.exists(FILE_DB_PRONOSTICI):
            df_cron = pd.read_csv(FILE_DB_PRONOSTICI)
            df_v = df_cron[
                df_cron['Risultato_Reale'].notna() &
                df_cron['PT_Reale'].notna() &
                (df_cron['Risultato_Reale'].astype(str).str.strip() != "N/D") &
                (df_cron['PT_Reale'].astype(str).str.strip() != "N/D")
            ].copy()
            if toggle_gold and 'Categoria' in df_v.columns:
                df_v = df_v[df_v['Categoria'] == '🏆 GOLD']
            if scelta_camp != 'TUTTI':
                df_v = df_v[df_v['League'] == scelta_camp]
            if not df_v.empty:
                st.session_state["pdf_stats_camp"] = (
                    genera_pdf_statistiche_singola_pagina(
                        titolo_report=f"STATISTICHE CAMPIONATO - {scelta_camp}",
                        sottotitolo=f"Filtro: {'Solo GOLD' if toggle_gold else 'Tutti i pronostici'}",
                        blocchi=[(f"Campionato: {scelta_camp}", df_v)],
                    ),
                    f"Delphi_Stats_{scelta_camp.replace(' ', '_')}.pdf",
                )

    if "pdf_stats_camp" in st.session_state:
        pdf_bytes_c, pdf_name_c = st.session_state["pdf_stats_camp"]
        st.download_button(
            label="🖨️ Scarica PDF Campionato (1 pagina)",
            data=pdf_bytes_c,
            file_name=pdf_name_c,
            mime="application/pdf",
            key="dl_pdf_campionato",
            use_container_width=True,
        )

    st.divider()
    st.subheader("🛡️ Analisi per Squadra")

    if os.path.exists(FILE_DB_PRONOSTICI):
        try:
            df_cron = pd.read_csv(FILE_DB_PRONOSTICI)
            tutte_squadre = set()
            for partita in df_cron['Partita'].dropna():
                if ' vs ' in str(partita):
                    tutte_squadre.update([t.strip() for t in str(partita).split(' vs ', 1)])
            lista_squadre = sorted(list(tutte_squadre))

            if lista_squadre:
                scelta_sq = st.selectbox("Seleziona la Squadra:", lista_squadre)
                if st.button(f"Analizza precisione {scelta_sq}", type="primary"):
                    analizza_performance_squadra_gold(scelta_sq, solo_gold=toggle_gold)
                    df_v = df_cron[
                        df_cron['Risultato_Reale'].notna() &
                        df_cron['PT_Reale'].notna() &
                        (df_cron['Risultato_Reale'].astype(str).str.strip() != "N/D") &
                        (df_cron['PT_Reale'].astype(str).str.strip() != "N/D")
                    ].copy()
                    if toggle_gold and 'Categoria' in df_v.columns:
                        df_v = df_v[df_v['Categoria'] == '🏆 GOLD']
                    split_partita = df_v['Partita'].astype(str).str.split(' vs ', n=1, expand=True)
                    if split_partita.shape[1] >= 2:
                        target_low = scelta_sq.strip().lower()
                        c_mask = split_partita[0].astype(str).str.strip().str.lower().str.contains(target_low, na=False)
                        a_mask = split_partita[1].astype(str).str.strip().str.lower().str.contains(target_low, na=False)
                        df_casa, df_fuori, df_tot = df_v[c_mask], df_v[a_mask], df_v[c_mask | a_mask]
                        if not df_tot.empty:
                            logo_sq = None
                            if st.session_state.get("pronostico_corrente"):
                                d_curr = st.session_state["pronostico_corrente"]
                                if target_low in str(d_curr.get("casa_nome", "")).lower():
                                    logo_sq = d_curr.get("logo_casa")
                                elif target_low in str(d_curr.get("fuori_nome", "")).lower():
                                    logo_sq = d_curr.get("logo_fuori")

                            st.session_state["pdf_stats_sq"] = (
                                genera_pdf_statistiche_squadra(
                                    squadra_target=scelta_sq,
                                    titolo_report=f"STATISTICHE SQUADRA - {scelta_sq}",
                                    sottotitolo=f"Filtro: {'Solo GOLD' if toggle_gold else 'Tutti i pronostici'}",
                                    blocchi=[
                                        ("Totale (Casa + Fuori)", df_tot),
                                        ("Solo in Casa", df_casa),
                                        ("Solo in Trasferta", df_fuori),
                                    ],
                                    logo_source=logo_sq,
                                ),
                                f"Delphi_Stats_{scelta_sq.replace(' ', '_')}.pdf",
                            )

                st.markdown(
                    """
                    <style>
                    /* Evita eventuali pill/badge 'None' residui in colonna Statistiche */
                    [data-testid="stMarkdownContainer"] p:empty { display: none; }
                    </style>
                    """,
                    unsafe_allow_html=True,
                )

                pdf_state = st.session_state.get("pdf_stats_sq")
                if isinstance(pdf_state, (tuple, list)) and len(pdf_state) == 2:
                    pdf_bytes_s, pdf_name_s = pdf_state
                    if isinstance(pdf_bytes_s, (bytes, bytearray)) and len(pdf_bytes_s) > 0:
                        nome_file_sicuro = (
                            str(pdf_name_s).strip()
                            if pdf_name_s
                            else f"Delphi_Stats_{scelta_sq.replace(' ', '_')}.pdf"
                        )
                        st.download_button(
                            label="🖨️ Scarica PDF Squadra (1 pagina)",
                            data=bytes(pdf_bytes_s),
                            file_name=nome_file_sicuro,
                            mime="application/pdf",
                            key="dl_pdf_squadra",
                            use_container_width=True,
                        )
                    else:
                        st.session_state.pop("pdf_stats_sq", None)
            else:
                st.info("Nessuna squadra trovata nel database.")
        except Exception:
            st.error("Errore lettura database per elenco squadre.")
    else:
        st.warning("Database non ancora creato.")

    st.divider()
    st.subheader("🔥 Radar Super Squadre (Top Performers)")
    st.info("Estrai istantaneamente le squadre più prevedibili dell'intero database per mercati specifici.")
    col_soglia, col_match, col_mercato = st.columns(3)
    with col_soglia: soglia_input = st.number_input("Soglia % YTD", min_value=50, max_value=100, value=85, step=5)
    with col_match: min_match_input = st.number_input("Minimo match salvati", min_value=1, max_value=40, value=5, step=1, help="Ignora chi ha giocato troppe poche partite")
    with col_mercato: mercato_input = st.selectbox("Filtra per Pronostico", ['Tutti'] + MERCATI_STATISTICHE)
    st.write("")
    if st.button("🚀 Estrai Lista Top Squadre", type="primary", use_container_width=True):
        trova_super_squadre(soglia=soglia_input / 100, min_match=min_match_input, mercato_filtro=mercato_input, solo_gold=toggle_gold)

with tab4:
    st.info("⏰ Aggiorna Serie A, Premier League, Championship, Liga, Bundesliga, Ligue 1, Primeira Liga, Eredivisie, Brasileirao Betano, UEFA CL e FIFA WC")

    if st.button("🌐 Aggiorna tutti i Dati"):
        with st.spinner("Aggiornamento database calcio, cache xG e storico minuti gol in corso..."):
            aggiorna_database_calcio()
            aggiorna_database_xg()
            aggiorna_database_minuti_gol(stagione="2026", forza_aggiornamento=True, mostra_anteprima=True)

    st.markdown("---")
    st.subheader("🤖 Autopilota: Generazione Massiva")
    st.info("Esegue l'algoritmo per TUTTE le partite in programma e popola la Cronologia in automatico.")
    col_giorni, col_genera = st.columns([1, 2])
    with col_giorni: giorni_massivi = st.number_input("Quanti giorni in avanti?", min_value=1, max_value=14, value=7)
    with col_genera:
        st.write("")
        st.write("")
        if st.button("🚀 Genera e Salva Pronostici Massivi", type="primary", use_container_width=True):
            genera_pronostici_massivi(giorni_massivi)

    st.markdown("---")
    st.subheader("🎯 Stato Cache xG (Automatica)")
    if os.path.exists(FILE_DB_XG):
        mtime_str = format_mtime_roma(FILE_DB_XG)
        df_xg_view = pd.DataFrame()
        try:
            df_xg_raw = pd.read_csv(FILE_DB_XG, sep=None, engine="python", encoding="utf-8-sig")
            norm = _normalizza_df_xg(df_xg_raw)
            if isinstance(norm, pd.DataFrame):
                df_xg_view = norm
        except Exception:
            df_xg_view = pd.DataFrame()

        st.success(
            f"📁 `{FILE_DB_XG}` attiva: **{len(df_xg_view)}** squadre - "
            f"ultimo aggiornamento: **{mtime_str}**."
        )

        if st.button("🗑️ Rimuovi Cache xG (torna ai gol reali)", use_container_width=True):
            os.remove(FILE_DB_XG)
            st.session_state["xg_mem_cache"] = {}
            st.success("✅ Cache xG rimossa: ora Delphi usa solo i gol reali.")
            st.rerun()
    else:
        st.info("ℹ️ Cache xG non presente.")
