import json
import os
import re
import time
from datetime import date, datetime
import pandas as pd
import requests
import streamlit as st
from fpdf import FPDF

from delphi_core import (
    COLONNE_MINUTI_GOL,
    FILE_DB_CALCIO,
    FILE_DB_XG,
    LEAGUE_MAP,
    LEGHE_EUROPEE,
    MAPPA_UNDERSTAT,
    XG_REQUEST_TIMEOUT,
    analizza_h2h,
    analizza_pericolosita_tempi,
    analizza_severita_arbitro,
    applica_filtro_gaussiano,
    calcola_criterio_kelly,
    calcola_late_goal_index,
    calcola_mpg_mug_da_db,
    calcola_rho_dinamico,
    calcola_tasso_zero_zero,
    calcola_trend_forma,
    carica_mappa_xg_locale,
    controlla_fatica,
    costruisci_minuti_df_core,
    estrai_top_10_europa,
    get_avg_goals_lega,
    get_stats,
    normalizza_chiave_squadra,
    poisson_probability,
    scansiona_segnali_gold,
    stima_quota,
)

FASCE_1T = {"1-15'", "16-30'", "31-45'"}
FASCE_2T = {"46-60'", "61-75'", "76-90'"}

API_TOKEN = "c7a609a0580f4200add2751d787b3c68"
FILE_DB_PRONOSTICI = "database_pronostici.csv"

MERCATI_STATISTICHE = [
    "1X2", "1X2 1°T", "Esito HT/FT",
    "U/O 2.5", "G/NG", "SGF",
    "SGC (Casa)", "SGO (Ospite)", "RE Finali",
    "RE 1°T", "Top 3 HT/FT", "MPG (Top 2)", "MUG (Top 2)",
]

# --- 1. CONFIGURAZIONE ---
st.set_page_config(page_title="Delphi Predictor Pro", layout="wide")

if os.path.exists("banner.png"):
    st.image("banner.png", use_container_width=True)
else:
    st.markdown("<h1 style='text-align: center;'>⚽ Delphi Predictor Pro</h1>", unsafe_allow_html=True)


# --- 2. CACHE XG E MINUTI (WRAPPER STREAMLIT) ---
@st.cache_data(ttl=86400, show_spinner=False)
def _carica_mappa_xg_da_csv(file_path, mtime):
    return carica_mappa_xg_locale(file_path)


def _salva_xg_in_cache_csv(nome_squadra, xg_fatti, xg_subiti):
    try:
        cols = ["Squadra", "xG_Fatti", "xG_Subiti", "Aggiornato_Il"]
        df_old = pd.read_csv(FILE_DB_XG) if os.path.exists(FILE_DB_XG) else pd.DataFrame(columns=cols)
        key_new = normalizza_chiave_squadra(nome_squadra)
        if not df_old.empty and "Squadra" in df_old.columns:
            df_old = df_old[df_old["Squadra"].apply(normalizza_chiave_squadra) != key_new]
        nuova = pd.DataFrame([{
            "Squadra": nome_squadra,
            "xG_Fatti": round(float(xg_fatti), 3),
            "xG_Subiti": round(float(xg_subiti), 3),
            "Aggiornato_Il": datetime.now().strftime("%Y-%m-%d %H:%M"),
        }])
        pd.concat([df_old, nuova], ignore_index=True).to_csv(FILE_DB_XG, index=False)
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
    key = normalizza_chiave_squadra(nome_squadra)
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


@st.cache_data(ttl=900, show_spinner=False)
def _costruisci_statistiche_minuti_memoria(df_giocate_json_tuple, squadre_tuple, refresh_token=0):
    if not df_giocate_json_tuple or not squadre_tuple:
        return pd.DataFrame(columns=COLONNE_MINUTI_GOL)
    records = [json.loads(item) for item in df_giocate_json_tuple]
    df_g = pd.DataFrame(records)
    return costruisci_minuti_df_core(df_g, squadre_tuple)


def aggiorna_database_minuti_gol(stagione="2026", forza_aggiornamento=True, mostra_anteprima=True):
    if not os.path.exists(FILE_DB_CALCIO):
        st.error("❌ Aggiorna prima il DB Calcio principale!")
        return None
    df_calcio = pd.read_csv(FILE_DB_CALCIO)
    giocate = df_calcio[df_calcio["Status"] == "FINISHED"].copy()
    if giocate.empty:
        st.warning("⚠️ Nessuna partita conclusa trovata nel DB Calcio per calcolare i tempi.")
        return None

    squadre_target = tuple(sorted(set(df_calcio["HomeTeam"].dropna()).union(set(df_calcio["AwayTeam"].dropna()))))
    if not squadre_target:
        st.warning("⚠️ Nessuna squadra trovata nel DB Calcio.")
        return None

    st.session_state.setdefault("minuti_memoria_refresh_token", 0)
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
    cached = st.session_state.get("df_minuti_gol_understat")
    if isinstance(cached, pd.DataFrame) and not cached.empty:
        return cached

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


# --- 3. PDF ---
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

    titolo_pulito = pulisci_per_pdf(titolo)
    pdf.set_font("Arial", "", 8.5)
    righe = pdf.multi_cell(larghezza - 6, h_riga, testo_pulito, split_only=True)
    altezza = max(11.0, pad_y * 2 + 5.0 + len(righe) * h_riga)

    if y_inizio + altezza > (297 - 8):
        pdf.add_page()
        y_inizio = pdf.get_y()

    pdf.set_fill_color(*bg_rgb)
    pdf.set_draw_color(*border_rgb)
    pdf.set_line_width(0.6)
    pdf.rect(x, y_inizio, larghezza, altezza, "DF")

    pdf.set_xy(x + 3, y_inizio + pad_y)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Arial", "B", 8.5)
    pdf.cell(0, 4.8, titolo_pulito, ln=True)

    pdf.set_x(x + 3)
    pdf.set_font("Arial", "", 8.5)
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
    pdf.rect(0, 0, 210, 30, "F")

    try:
        if d.get("logo_casa"):
            pdf.image(d["logo_casa"], 15, 6, 18)
        if d.get("logo_fuori"):
            pdf.image(d["logo_fuori"], 175, 6, 18)
    except Exception:
        pass

    pdf.set_y(6)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Arial", "B", 16)
    pdf.cell(0, 8, "DELPHI PREDICTOR PRO", ln=True, align="C")
    pdf.set_font("Arial", "B", 12)
    pdf.cell(0, 7, "PRONOSTICI PARTITA", ln=True, align="C")

    pdf.set_text_color(0, 0, 0)
    pdf.set_y(33)

    pdf.set_font("Arial", "B", 14)
    pdf.cell(0, 7, pulisci_per_pdf(d["Partita"]), ln=True, align="C")

    pdf.set_font("Arial", "I", 9.5)
    pdf.cell(0, 5.5, f"Campionato: {pulisci_per_pdf(d.get('League', 'N.D.'))}  |  Evento del {d['Data']} - Ore {d['Ora']}", ln=True, align="C")
    pdf.ln(1.5)

    alert_parti = []
    if d.get("is_big_match"):
        alert_parti.append("Big Match/Derby: probabile partita molto tattica.")
    if d.get("is_fine_stagione"):
        alert_parti.append("Allerta fine stagione: rush finale.")
    if not d.get("rodaggio_completato", True):
        alert_parti.append("Campionato in fase iniziale (< 5 match per squadra).")
    if alert_parti:
        _disegna_box_pdf(pdf, "ALERT MATCH", "  |  ".join(alert_parti), (135, 28, 38), (239, 68, 68))

    insight_txt = d.get("market_advice", "")
    if insight_txt:
        _disegna_box_pdf(pdf, "INSIGHT DELPHI", insight_txt, (16, 42, 67), (56, 189, 248))

    try:
        fiducia_val = int(str(d.get("Fiducia", "0")).replace("%", "").strip())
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
    pdf.set_font("Arial", "B", 9.5)
    pdf.cell(95, 6, " Dettagli Tecnici", border=1, fill=True)
    pdf.cell(95, 6, " Analisi Distribuzione Gol", border=1, ln=True, fill=True)

    pdf.set_font("Arial", "", 8.5)
    y_start = pdf.get_y()
    info_tec = f"Arbitro: {pulisci_per_pdf(d.get('arbitro', 'N.D.'))} (Impatto: {d.get('molt_arbitro', 1.0)}x)\nGol Finale (LG): {d['lg']:.2f}"
    pdf.multi_cell(95, 5, info_tec, border=1)

    pdf.set_xy(105, y_start)
    tempi_tec = f"Tempo con + gol: {pulisci_per_pdf(d['tempo_top'])}\nCasa: {d['dist_1t_h']}% 1T / {d['dist_2t_h']}% 2T  |  Ospite: {d['dist_1t_a']}% 1T / {d['dist_2t_a']}% 2T"
    pdf.multi_cell(95, 5, tempi_tec, border=1)
    pdf.ln(2.5)

    pdf.set_fill_color(240, 240, 240)
    pdf.set_font("Arial", "B", 9.5)
    pdf.cell(95, 6, f" Forma {pulisci_per_pdf(d['casa_nome'])}", border=1, fill=True)
    pdf.cell(95, 6, f" Forma {pulisci_per_pdf(d['fuori_nome'])}", border=1, ln=True, fill=True)

    def converti_forma(trend_emoji):
        if not trend_emoji:
            return "N.D."
        t = trend_emoji.replace("🟢", " V ").replace("🟡", " N ").replace("🔴", " P ")
        return pulisci_per_pdf(t)

    pdf.set_font("Arial", "", 8.5)
    pdf.cell(95, 6, f"Ultime 4: {converti_forma(d.get('Trend_Casa', ''))}  |  xG: {d.get('xg_casa', 'N/D')}", border=1, align="C")
    pdf.cell(95, 6, f"Ultime 4: {converti_forma(d.get('Trend_Fuori', ''))}  |  xG: {d.get('xg_fuori', 'N/D')}", border=1, ln=True, align="C")
    pdf.ln(2.5)

    pdf.set_font("Arial", "B", 10.5)
    pdf.set_fill_color(0, 96, 156)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(190, 7, " PRONOSTICI PRINCIPALI", ln=True, fill=True)

    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Arial", "B", 9.5)
    pdf.cell(63, 7, f"Finale: {pulisci_per_pdf(d.get('1X2', 'N.D.'))}", border=1, align="C")
    pdf.cell(63, 7, f"1° Tempo: {pulisci_per_pdf(d.get('1X2 1°T', 'N.D.'))}", border=1, align="C")
    pdf.cell(64, 7, f"HT/FT: {pulisci_per_pdf(d.get('Esito HT/FT', 'N.D.'))}", border=1, ln=True, align="C")
    pdf.ln(2.5)

    pdf.set_font("Arial", "B", 10)
    pdf.set_fill_color(0, 96, 156)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(190, 7, " UNDER/OVER E GOL/NOGOL", ln=True, fill=True)

    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Arial", "B", 9.5)
    p_over = 1 - d["pu"]
    p_nogol = 1 - d["pg"]
    esito_uo = "UNDER 2.5" if d["pu"] >= p_over else "OVER 2.5"
    esito_gng = "GOL" if d["pg"] >= p_nogol else "NO GOL"
    pdf.cell(95, 7, esito_uo, border=1, align="C")
    pdf.cell(95, 7, esito_gng, border=1, ln=True, align="C")
    pdf.ln(2.5)

    pdf.set_font("Arial", "B", 10)
    pdf.set_fill_color(0, 96, 156)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(190, 7, " SOMMA GOL", ln=True, fill=True)

    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Arial", "", 8.5)
    pdf.cell(190, 5.5, f"SOMMA GOL FINALE: {pulisci_per_pdf(d.get('SGF', 'N.D.'))}", border=1, ln=True)
    pdf.cell(190, 5.5, f"SOMMA GOL CASA: {pulisci_per_pdf(d.get('SGC', 'N.D.'))}", border=1, ln=True)
    pdf.cell(190, 5.5, f"SOMMA GOL OSPITE: {pulisci_per_pdf(d.get('SGO', 'N.D.'))}", border=1, ln=True)
    pdf.ln(2.5)

    pdf.set_font("Arial", "B", 10)
    pdf.set_fill_color(0, 96, 156)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(190, 7, " RISULTATI ESATTI", ln=True, fill=True)

    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Arial", "", 8.5)
    pdf.multi_cell(190, 5, f"TOP 6 RE FINALI: {pulisci_per_pdf(d.get('Top 6 RE Finali', 'N.D.'))}", border=1)
    pdf.cell(190, 5.5, f"TOP 3 RE 1°T: {pulisci_per_pdf(d.get('Top 3 RE 1°T', 'N.D.'))}", border=1, ln=True)
    pdf.ln(2.5)

    pdf.set_font("Arial", "B", 10)
    pdf.set_fill_color(0, 96, 156)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(190, 7, " MINUTO PRIMO GOL (MPG) E ULTIMO GOL (MUG)", ln=True, fill=True)

    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Arial", "", 8.5)
    pdf.cell(190, 5.5, f"TOP 2 FASCE MPG (Primo Gol): {pulisci_per_pdf(d.get('mpg_top2', d.get('mpg_top3', 'N.D.')))}", border=1, ln=True)
    pdf.cell(190, 5.5, f"TOP 2 FASCE MUG (Ultimo Gol): {pulisci_per_pdf(d.get('mug_top2', d.get('mug_top3', 'N.D.')))}", border=1, ln=True)
    pdf.cell(
        190,
        5.5,
        f"Fonte: {pulisci_per_pdf(d.get('fonte_minuti', 'N.D.'))} | Media MPG: {pulisci_per_pdf(d.get('media_mpg_str', 'N.D.'))} | Media MUG: {pulisci_per_pdf(d.get('media_mug_str', 'N.D.'))}",
        border=1,
        ln=True,
    )

    return pdf.output(dest="S").encode("latin-1", errors="replace")


# --- 4. CHECK MERCATI & DATABASE ---
def check_1x2(pred, home, away):
    d = "1" if home > away else ("2" if away > home else "X")
    return str(pred).strip() == d


def check_uo(pred, home, away):
    d = "OVER 2.5" if (home + away) > 2.5 else "UNDER 2.5"
    return str(pred).strip().upper() == d


def check_gng(pred, home, away):
    d = "GOL" if home > 0 and away > 0 else "NOGOL"
    return str(pred).strip().upper() == d


def check_in_list(pred_string, value_to_find):
    preds = [p.strip() for p in str(pred_string).split(",")]
    return str(value_to_find).strip() in preds


def estrai_fasce_da_stringa(pred_string):
    if not pred_string or str(pred_string).strip() in ("", "N/D", "nan", "None"):
        return []
    return [re.sub(r"\s*\(Q:\s*[^)]+\)", "", parte).strip() for parte in str(pred_string).split(",") if parte.strip()]


def check_mpg_top2(pred_mpg_str, h, a, ph, pa):
    fasce = estrai_fasce_da_stringa(pred_mpg_str)
    if not fasce:
        return False
    gol_1t = (ph + pa) > 0
    gol_2t = ((h - ph) + (a - pa)) > 0
    if not gol_1t and not gol_2t:
        return False
    return (gol_1t and any(f in FASCE_1T for f in fasce)) or (not gol_1t and gol_2t and any(f in FASCE_2T for f in fasce))


def check_mug_top2(pred_mug_str, h, a, ph, pa):
    fasce = estrai_fasce_da_stringa(pred_mug_str)
    if not fasce:
        return False
    gol_1t = (ph + pa) > 0
    gol_2t = ((h - ph) + (a - pa)) > 0
    if not gol_1t and not gol_2t:
        return False
    return any(f in FASCE_2T for f in fasce) if gol_2t else any(f in FASCE_1T for f in fasce)


def get_db_columns():
    return [
        "Data", "Ora", "League", "Partita", "Fiducia", "Affidabilità", "Categoria",
        "1X2", "1X2 1°T", "Esito HT/FT", "U/O 2.5", "G/NG", "SGF", "SGC", "SGO",
        "Top 6 RE Finali", "Top 3 RE 1°T", "Top 3 HT/FT", "MPG Top 2", "MUG Top 2",
        "Fatica", "Match_ID", "Risultato_Reale", "PT_Reale",
    ]


def inizializza_db():
    columns = get_db_columns()
    if not os.path.exists(FILE_DB_PRONOSTICI):
        pd.DataFrame(columns=columns).to_csv(FILE_DB_PRONOSTICI, index=False)
        return
    try:
        df = pd.read_csv(FILE_DB_PRONOSTICI)
        mancanti = [c for c in columns if c not in df.columns]
        if mancanti:
            for c in mancanti:
                df[c] = "N/D"
            df.to_csv(FILE_DB_PRONOSTICI, index=False)
    except Exception:
        pd.DataFrame(columns=columns).to_csv(FILE_DB_PRONOSTICI, index=False)


inizializza_db()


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
        for campo in ["SGF", "SGC", "SGO", "Top 6 RE Finali", "Top 3 RE 1°T", "Top 3 HT/FT", "MPG Top 2", "MUG Top 2"]:
            if campo in dati_puliti:
                dati_puliti[campo] = re.sub(r"\s\(Q:\s\d+\.\d+\)", "", str(dati_puliti[campo]))

        nuova_riga = {col: dati_puliti.get(col, "N/D") for col in columns}
        nuovo_id = normalizza_match_id(nuova_riga.get("Match_ID"))
        if not df_old.empty and nuovo_id:
            df_old = df_old[df_old["Match_ID"].apply(normalizza_match_id) != nuovo_id]

        pd.concat([df_old, pd.DataFrame([nuova_riga])], ignore_index=True).to_csv(FILE_DB_PRONOSTICI, index=False)
        return True
    except Exception as e:
        st.error(f"❌ Errore salvataggio: {e}")
        return False


# --- 5. API & ANALISI ---
def aggiorna_database_calcio():
    headers = {"X-Auth-Token": API_TOKEN}
    competitions = ["SA", "PL", "ELC", "PD", "BL1", "FL1", "CL", "PPL", "DED", "BSA"]
    rows, log_report = [], []
    progress_bar = st.progress(0)
    status_text = st.empty()

    try:
        for i, comp in enumerate(competitions):
            status_text.text(f"Scarico {comp}...")
            r = requests.get(f"https://api.football-data.org/v4/competitions/{comp}/matches", headers=headers)
            if r.status_code == 200:
                matches = r.json().get("matches", [])
                if matches:
                    log_report.append({
                        "Lega": comp, "Match Estratti": len(matches),
                        "Data Primo Match": matches[0]["utcDate"][:10],
                        "Data Ultimo Match": matches[-1]["utcDate"][:10], "Stato": "✅ OK",
                    })
                else:
                    log_report.append({"Lega": comp, "Match Estratti": 0, "Data Primo Match": "-", "Data Ultimo Match": "-", "Stato": "⚠️ VUOTO"})

                for m in matches:
                    home = m["homeTeam"]["shortName"] or m["homeTeam"]["name"]
                    away = m["awayTeam"]["shortName"] or m["awayTeam"]["name"]
                    ref = m["referees"][0]["name"] if m.get("referees") else "N.D."
                    rows.append([
                        comp, m["utcDate"], home, away, m["status"],
                        m["score"]["fullTime"]["home"], m["score"]["fullTime"]["away"],
                        m["score"]["halfTime"]["home"], m["score"]["halfTime"]["away"],
                        ref, m["id"], m["homeTeam"].get("crest", ""), m["awayTeam"].get("crest", ""),
                    ])
            else:
                log_report.append({"Lega": comp, "Match Estratti": 0, "Data Primo Match": "-", "Data Ultimo Match": "-", "Stato": f"❌ Errore API {r.status_code}"})
            time.sleep(1)
            progress_bar.progress((i + 1) / len(competitions))

        df_new = pd.DataFrame(rows, columns=[
            "League", "Date", "HomeTeam", "AwayTeam", "Status",
            "FTHG", "FTAG", "HTHG", "HTAG", "Referee", "ID", "HomeCrest", "AwayCrest",
        ])
        df_new.to_csv(FILE_DB_CALCIO, index=False)
        status_text.empty()
        st.success("✅ Database Calcio aggiornato con successo! Loghi acquisiti.")

        with st.expander("📋 Mostra Report Dettagliato API", expanded=True):
            df_log = pd.DataFrame(log_report)
            df_log["Lega"] = df_log["Lega"].map(lambda x: LEAGUE_MAP.get(x, x))
            st.dataframe(df_log, use_container_width=True, hide_index=True)
    except Exception as e:
        st.error(f"Errore aggiornamento dati: {e}")


def aggiorna_risultati_pronostici():
    if not os.path.exists(FILE_DB_PRONOSTICI):
        return
    df = pd.read_csv(FILE_DB_PRONOSTICI)
    headers = {"X-Auth-Token": API_TOKEN}
    changes = 0
    progress_bar = st.progress(0)
    ids_verificati = set()

    for i, row in df.iterrows():
        match_id_norm = normalizza_match_id(row.get("Match_ID"))
        if row.get("Risultato_Reale") == "N/D" and match_id_norm and match_id_norm not in ids_verificati:
            try:
                r = requests.get(f"https://api.football-data.org/v4/matches/{int(match_id_norm)}", headers=headers)
                if r.status_code == 200:
                    data = r.json()
                    if data.get("status") == "FINISHED":
                        score = data.get("score", {})
                        f_h, f_a = score.get("fullTime", {}).get("home"), score.get("fullTime", {}).get("away")
                        p_h, p_a = score.get("halfTime", {}).get("home"), score.get("halfTime", {}).get("away")
                        if f_h is not None and f_a is not None:
                            mask_id = df["Match_ID"].apply(normalizza_match_id) == match_id_norm
                            df.loc[mask_id, "Risultato_Reale"] = f"{int(f_h)}-{int(f_a)}"
                            if p_h is not None and p_a is not None:
                                df.loc[mask_id, "PT_Reale"] = f"{int(p_h)}-{int(p_a)}"
                            ids_verificati.add(match_id_norm)
                            changes += 1
                time.sleep(1)
            except Exception:
                pass
        progress_bar.progress((i + 1) / len(df))

    if changes > 0:
        df.to_csv(FILE_DB_PRONOSTICI, index=False)
        st.success(f"Aggiornati {changes} risultati!")
    else:
        st.info("Nessun nuovo risultato trovato.")


def esegui_analisi(nome_input, pen_h=1.0, pen_a=1.0, is_big_match=False, match_id_target=None):
    if not os.path.exists(FILE_DB_CALCIO):
        st.error("Database Calcio mancante. Aggiorna il DB")
        return None

    df = pd.read_csv(FILE_DB_CALCIO)
    df["Date"] = pd.to_datetime(df["Date"], utc=True)
    today = pd.Timestamp.now(tz="UTC").normalize()

    future_matches = df[
        (df["Status"].isin(["TIMED", "SCHEDULED", "LIVE", "IN_PLAY", "POSTPONED"]))
        & (df["HomeTeam"].str.contains(nome_input, case=False, na=False) | df["AwayTeam"].str.contains(nome_input, case=False, na=False))
        & (df["Date"] >= today)
    ].sort_values(by="Date")

    if future_matches.empty:
        st.warning(f"Nessun prossimo match trovato per '{nome_input}'.")
        return None

    if match_id_target:
        match_cercato = future_matches[future_matches["ID"].astype(str) == str(match_id_target)]
        if match_cercato.empty:
            return None
        m = match_cercato.iloc[0]
    else:
        m = future_matches.iloc[0]

    dt_event_ita = m["Date"].tz_convert("Europe/Rome")
    casa, fuori = m["HomeTeam"], m["AwayTeam"]
    codice_lega = m["League"]
    nome_lega = LEAGUE_MAP.get(codice_lega, codice_lega)
    giocate = df[df["Status"] == "FINISHED"].copy()

    arbitro = str(m.get("Referee", "N.D."))
    molt_arbitro = analizza_severita_arbitro(giocate, arbitro)
    avg_g = get_avg_goals_lega(giocate, codice_lega, fallback_df=giocate)

    att_h, dif_h = get_stats(casa, True, giocate)
    att_a, dif_a = get_stats(fuori, False, giocate)

    xg_fatti_h, xg_subiti_h = ottieni_xg_understat(casa, usa_remoto=False)
    xg_fatti_a, xg_subiti_a = ottieni_xg_understat(fuori, usa_remoto=False)
    if xg_fatti_h is not None and xg_fatti_a is not None:
        att_h = (att_h * 0.4) + (xg_fatti_h * 0.6)
        dif_h = (dif_h * 0.4) + (xg_subiti_h * 0.6)
        att_a = (att_a * 0.4) + (xg_fatti_a * 0.6)
        dif_a = (dif_a * 0.4) + (xg_subiti_a * 0.6)

    xg_str_h = f"{xg_fatti_h:.2f} fatti / {xg_subiti_h:.2f} subiti (xG Cache)" if xg_fatti_h is not None else "N/D (Usa gol reali)"
    xg_str_a = f"{xg_fatti_a:.2f} fatti / {xg_subiti_a:.2f} subiti (xG Cache)" if xg_fatti_a is not None else "N/D (Usa gol reali)"

    trend_h, molt_forma_h = calcola_trend_forma(giocate, casa)
    trend_a, molt_forma_a = calcola_trend_forma(giocate, fuori)
    m_h2h_h, m_h2h_a, _ = analizza_h2h(giocate, casa, fuori)

    exp_h = (att_h * dif_a / avg_g) * molt_forma_h * (2 - molt_arbitro) * pen_h * m_h2h_h
    exp_a = (att_a * dif_h / avg_g) * molt_forma_a * (2 - molt_arbitro) * pen_a * m_h2h_a
    if is_big_match:
        exp_h = max(0.85, min(3.2, exp_h))
        exp_a = max(0.65, min(2.8, exp_a))

    p1 = px = p2 = pu = pg = tot = 0.0
    sgf = {i: 0.0 for i in range(12)}
    sgc = {i: 0.0 for i in range(6)}
    sgo = {i: 0.0 for i in range(6)}
    re_fin_grezzi = []

    rho = calcola_rho_dinamico(casa, fuori, giocate)
    zip_multiplier = 1.15 if (calcola_tasso_zero_zero(giocate, casa) >= 0.25 and calcola_tasso_zero_zero(giocate, fuori) >= 0.25) else 1.0
    mese_match = dt_event_ita.month
    is_fine_stagione = (nome_lega == "Serie A Brasile" and mese_match in [11, 12]) or (nome_lega != "Serie A Brasile" and mese_match in [4, 5])

    for i in range(6):
        for j in range(6):
            prob = poisson_probability(i, exp_h) * poisson_probability(j, exp_a)
            if i == 0 and j == 0:
                prob *= max(0, 1 - exp_h * exp_a * rho) * zip_multiplier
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
            if i + j <= 2:
                pu += prob
            if i > 0 and j > 0:
                pg += prob
            sgf[i + j] += prob
            sgc[i] += prob
            sgo[j] += prob
            re_fin_grezzi.append({"s": f"{i}-{j}", "p": prob})

    if tot > 0:
        p1 /= tot; px /= tot; p2 /= tot; pu /= tot; pg /= tot
        for k in sgf: sgf[k] /= tot
        for k in sgc: sgc[k] /= tot
        for k in sgo: sgo[k] /= tot
        re_fin = [{"s": item["s"], "p": item["p"] / tot} for item in re_fin_grezzi]
    else:
        re_fin = re_fin_grezzi

    eh1, ea1 = exp_h * 0.42, exp_a * 0.42
    prob_1t = {"1": 0.0, "X": 0.0, "2": 0.0}
    re_1t_grezzi = []
    tot_ht = 0.0
    rho_ht = -0.15

    for i in range(4):
        for j in range(4):
            pb = poisson_probability(i, eh1) * poisson_probability(j, ea1)
            if i == 0 and j == 0:
                pb *= max(0, 1 - eh1 * ea1 * rho_ht)
            elif i == 0 and j == 1:
                pb *= max(0, 1 + eh1 * rho_ht)
            elif i == 1 and j == 0:
                pb *= max(0, 1 + ea1 * rho_ht)
            elif i == 1 and j == 1:
                pb *= max(0, 1 - rho_ht)
            tot_ht += pb
            re_1t_grezzi.append({"s": f"{i}-{j}", "p": pb})
            sign = "1" if i > j else ("2" if j > i else "X")
            prob_1t[sign] += pb

    if tot_ht > 0:
        for k in prob_1t: prob_1t[k] /= tot_ht
        re_1t = [{"s": item["s"], "p": item["p"] / tot_ht} for item in re_1t_grezzi]
    else:
        re_1t = re_1t_grezzi

    prob_ft = {"1": p1, "X": px, "2": p2}
    pf_final_dict = {}
    cond_prob = {
        "1": {"1": 0.55, "X": 0.40, "2": 0.05},
        "X": {"1": 0.15, "X": 0.70, "2": 0.15},
        "2": {"1": 0.05, "X": 0.40, "2": 0.55},
    }
    for ft in ["1", "X", "2"]:
        for ht in ["1", "X", "2"]:
            pf_final_dict[f"{ht}-{ft}"] = (prob_1t[ht] * prob_ft[ft]) * cond_prob[ft][ht]
    total_pf = sum(pf_final_dict.values())
    if total_pf > 0:
        for k in pf_final_dict: pf_final_dict[k] /= total_pf

    items_htft = sorted(pf_final_dict.items(), key=lambda x: x[1], reverse=True)[:3]
    top_pf_string = ", ".join([f"{k} (Q: {stima_quota(v):.2f})" for k, v in items_htft])

    d_1x2 = "1" if (p1 >= px and p1 >= p2) else ("2" if p2 >= px else "X")
    d_1x2_ht = max(prob_1t, key=prob_1t.get)
    d_htft = f"{d_1x2_ht}/{d_1x2}"
    d_uo = "UNDER 2.5" if pu >= 0.5 else "OVER 2.5"
    d_gng = "GOL" if pg >= 0.5 else "NOGOL"

    dist_1t_h, dist_2t_h = analizza_pericolosita_tempi(giocate, casa)
    dist_1t_a, dist_2t_a = analizza_pericolosita_tempi(giocate, fuori)
    avg_1t, avg_2t = (dist_1t_h + dist_1t_a) / 2, (dist_2t_h + dist_2t_a) / 2
    tempo_top = "Campionato non iniziato" if (avg_1t == 0.0 and avg_2t == 0.0) else ("1° Tempo" if avg_1t > avg_2t else "2° Tempo")

    df_minuti = carica_minuti_in_memoria(stagione="2026", squadre_coinvolte=[casa, fuori], df_giocate=giocate)
    fatica_match = controlla_fatica(df, casa, dt_event_ita.strftime("%d/%m/%Y")) or controlla_fatica(df, fuori, dt_event_ita.strftime("%d/%m/%Y"))
    mpg_mug_res = calcola_mpg_mug_da_db(casa, fuori, exp_h, exp_a, dist_1t_h, dist_2t_h, dist_1t_a, dist_2t_a, fatica=fatica_match, df_minuti=df_minuti)

    def formatta_somma(diz, limite, top_n):
        items = sorted(diz.items(), key=lambda x: x[1], reverse=True)[:top_n]
        return ", ".join([f"{str(k) if k < limite else '>'+str(limite-1)} (Q: {stima_quota(v):.2f})" for k, v in items])

    def formatta_re(lista, top_n):
        items = sorted(lista, key=lambda x: x["p"], reverse=True)[:top_n]
        return ", ".join([f"{v['s']} (Q: {stima_quota(v['p']):.2f})" for v in items])

    partite_h = len(giocate[(giocate["HomeTeam"] == casa) | (giocate["AwayTeam"] == casa)])
    partite_a = len(giocate[(giocate["HomeTeam"] == fuori) | (giocate["AwayTeam"] == fuori)])

    ADVICE_MAP = {
        "Bundesliga": "🏆 TOP: 1X2, U/O 2.5 e Risultati Esatti | ⛔ EVITA: Gol/NoGol",
        "La Liga": "🎯 TOP: Risultati Esatti Finali | ⛔ EVITA: 1X2",
        "Serie A": "🎯 TOP: Risultati Esatti Finali | ⛔ EVITA: 1X2",
        "Ligue 1": "⚽ TOP: U/O 2.5 e Gol/NoGol | ⛔ EVITA: 1X2",
        "Championship": "✅ Campionato solido e bilanciato su tutti i pronostici",
        "Primeira Liga": "⏱️ TOP: Risultati Esatti 1° Tempo | ⛔ EVITA: Gol/NoGol",
        "UEFA Champions League": "⚽ TOP: U/O 2.5 | ⛔ EVITA: Risultati Esatti",
        "Eredivisie": "⚽ TOP: U/O 2.5 | ⛔ EVITA: Risultati Esatti (rischio goleade)",
        "Premier League": "🛑 CAMPIONATO OSTICO: Agire solo con Fiducia altissima (>70%)",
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
        "SGF": formatta_somma(sgf, 5, 3),
        "SGC": formatta_somma(sgc, 3, 2),
        "SGO": formatta_somma(sgo, 3, 2),
        "Top 6 RE Finali": formatta_re(re_fin, 6),
        "Top 3 RE 1°T": formatta_re(re_1t, 3),
        "Top 3 HT/FT": top_pf_string,
        "MPG Top 2": mpg_mug_res["mpg_top2"],
        "MUG Top 2": mpg_mug_res["mug_top2"],
        "Match_ID": m.get("ID", "N/A"),
        "Risultato_Reale": "N/D", "PT_Reale": "N/D",
        "p1": p1, "px": px, "p2": p2, "pu": pu, "pg": pg,
        "dist_1t_h": dist_1t_h, "dist_2t_h": dist_2t_h,
        "dist_1t_a": dist_1t_a, "dist_2t_a": dist_2t_a, "tempo_top": tempo_top,
        "casa_nome": casa, "fuori_nome": fuori,
        "lg": calcola_late_goal_index(casa, fuori),
        "arbitro": arbitro, "molt_arbitro": molt_arbitro,
        "Trend_Casa": trend_h, "Trend_Fuori": trend_a,
        "Forma_H": molt_forma_h, "Forma_A": molt_forma_a,
        "is_big_match": is_big_match,
        "logo_casa": m.get("HomeCrest"), "logo_fuori": m.get("AwayCrest"),
        "rodaggio_completato": partite_h >= 5 and partite_a >= 5,
        "market_advice": ADVICE_MAP.get(nome_lega, "Dati neutri per questo campionato."),
        "is_fine_stagione": is_fine_stagione,
        "1X2 1°T": d_1x2_ht, "Esito HT/FT": d_htft,
        "p_1t_max": prob_1t[d_1x2_ht],
        "p_htft_max": pf_final_dict.get(f"{d_1x2_ht}-{d_1x2}", 0.0),
        "xg_casa": xg_str_h, "xg_fuori": xg_str_a,
        "raw_re_fin": re_fin, "raw_re_1t": re_1t, "raw_htft": pf_final_dict,
        "raw_sgf": sgf, "raw_sgc": sgc, "raw_sgo": sgo,
        "mpg_top3": mpg_mug_res["mpg_top3"], "mug_top3": mpg_mug_res["mug_top3"],
        "fonte_minuti": mpg_mug_res["fonte_minuti"],
        "media_mpg_str": mpg_mug_res["media_mpg_str"], "media_mug_str": mpg_mug_res["media_mug_str"],
        "raw_mpg": mpg_mug_res["mpg_raw"], "raw_mug": mpg_mug_res["mug_raw"],
    }


def genera_pronostici_massivi(giorni_anticipo=7):
    if not os.path.exists(FILE_DB_CALCIO):
        st.error("❌ Aggiorna prima il DB Calcio!")
        return
    df_calcio = pd.read_csv(FILE_DB_CALCIO)
    df_calcio["Date"] = pd.to_datetime(df_calcio["Date"], utc=True)
    today = pd.Timestamp.now(tz="UTC").normalize()
    limite = today + pd.Timedelta(days=giorni_anticipo)

    match_validi = df_calcio[
        (df_calcio["Status"].isin(["TIMED", "SCHEDULED"]))
        & (df_calcio["Date"].dt.normalize() >= today)
        & (df_calcio["Date"].dt.normalize() <= limite)
    ]
    columns = get_db_columns()
    if os.path.exists(FILE_DB_PRONOSTICI):
        df_pron = pd.read_csv(FILE_DB_PRONOSTICI)
        id_fatti = df_pron["Match_ID"].apply(normalizza_match_id).tolist()
    else:
        df_pron = pd.DataFrame(columns=columns)
        id_fatti = []

    match_da_fare = match_validi[~match_validi["ID"].apply(normalizza_match_id).isin(id_fatti)]
    if match_da_fare.empty:
        st.info("👍 Tutti i match dei prossimi giorni sono già stati pronosticati e salvati!")
        return

    progress_bar = st.progress(0)
    nuove_righe = []
    for i, row in match_da_fare.reset_index().iterrows():
        try:
            res = esegui_analisi(row["HomeTeam"], match_id_target=row["ID"])
            if res and str(res.get("Match_ID")) == str(row["ID"]):
                dati_puliti = res.copy()
                for campo in ["SGF", "SGC", "SGO", "Top 6 RE Finali", "Top 3 RE 1°T", "Top 3 HT/FT", "MPG Top 2", "MUG Top 2"]:
                    if campo in dati_puliti:
                        dati_puliti[campo] = re.sub(r"\s\(Q:\s\d+\.\d+\)", "", str(dati_puliti[campo]))
                f_h = controlla_fatica(df_calcio, res["casa_nome"], res["Data"])
                f_a = controlla_fatica(df_calcio, res["fuori_nome"], res["Data"])
                dati_puliti["Fatica"] = "SÌ" if (f_h or f_a) else "NO"
                nuove_righe.append({col: dati_puliti.get(col, "N/D") for col in columns})
        except Exception:
            pass
        progress_bar.progress((i + 1) / len(match_da_fare))

    if nuove_righe:
        pd.concat([df_pron, pd.DataFrame(nuove_righe)], ignore_index=True).to_csv(FILE_DB_PRONOSTICI, index=False)
        st.success(f"🚀 Fatto! Aggiunti {len(nuove_righe)} nuovi pronostici al database.")
        time.sleep(2)
        st.rerun()


def valuta_mercati_riga(row, h, a, ph, pa, real_htft):
    return {
        "1X2": check_1x2(row["1X2"], h, a),
        "1X2 1°T": check_1x2(row.get("1X2 1°T", "N/D"), ph, pa),
        "Esito HT/FT": str(row.get("Esito HT/FT", "N/D")).replace("/", "-") == real_htft,
        "U/O 2.5": check_uo(row["U/O 2.5"], h, a),
        "G/NG": check_gng(row["G/NG"], h, a),
        "SGF": check_in_list(row["SGF"], h + a),
        "SGC (Casa)": check_in_list(row["SGC"], h),
        "SGO (Ospite)": check_in_list(row["SGO"], a),
        "RE Finali": check_in_list(row["Top 6 RE Finali"], row["Risultato_Reale"]),
        "RE 1°T": check_in_list(row["Top 3 RE 1°T"], f"{ph}-{pa}"),
        "Top 3 HT/FT": check_in_list(row["Top 3 HT/FT"], real_htft),
        "MPG (Top 2)": check_mpg_top2(row.get("MPG Top 2", "N/D"), h, a, ph, pa),
        "MUG (Top 2)": check_mug_top2(row.get("MUG Top 2", "N/D"), h, a, ph, pa),
    }


def analizza_performance_campionato(camp_filtro, solo_gold=False):
    if not os.path.exists(FILE_DB_PRONOSTICI):
        st.warning("Cronologia pronostici non trovata.")
        return
    df_cron = pd.read_csv(FILE_DB_PRONOSTICI)
    df_v = df_cron[
        df_cron["Risultato_Reale"].notna()
        & df_cron["PT_Reale"].notna()
        & (df_cron["Risultato_Reale"].astype(str).str.strip() != "N/D")
        & (df_cron["PT_Reale"].astype(str).str.strip() != "N/D")
    ].copy()
    if solo_gold and "Categoria" in df_v.columns:
        df_v = df_v[df_v["Categoria"] == "🏆 GOLD"]
    if camp_filtro != "TUTTI":
        df_v = df_v[df_v["League"] == camp_filtro]
    if df_v.empty:
        st.info(f"Nessun match con dati completi trovato per {camp_filtro}.")
        return

    st.success(f"Analisi completata su {len(df_v)} match per {camp_filtro}")
    stats = {k: [0, 0] for k in MERCATI_STATISTICHE}
    for _, row in df_v.iterrows():
        try:
            h, a = map(int, str(row["Risultato_Reale"]).split("-"))
            ph, pa = map(int, str(row["PT_Reale"]).split("-"))
            real_htft = f"{'1' if ph > pa else ('2' if pa > ph else 'X')}-{'1' if h > a else ('2' if a > h else 'X')}"
            for mercato, preso in valuta_mercati_riga(row, h, a, ph, pa, real_htft).items():
                stats[mercato][1] += 1
                if preso:
                    stats[mercato][0] += 1
        except Exception:
            continue

    keys = list(stats.keys())
    for i in range(0, len(keys), 3):
        cols = st.columns(3)
        for j in range(3):
            if i + j < len(keys):
                market = keys[i + j]
                v, t = stats[market]
                if t > 0:
                    wr = v / t
                    with cols[j]:
                        st.metric(market, f"{wr:.1%}", f"{v}/{t}", delta_color="normal" if wr < 0.75 else "inverse")
                        if wr >= 0.75:
                            st.markdown("🏆 **SOGLIA GOLD**")

    st.divider()
    win_rates = [v[0] / v[1] if v[1] > 0 else 0 for v in stats.values()]
    colori = ["#FFD700" if wr >= 0.75 else "#4A90E2" for wr in win_rates]
    st.bar_chart(pd.DataFrame({"Mercato": list(stats.keys()), "Win Rate": win_rates, "Colore": colori}), x="Mercato", y="Win Rate", color="Colore")


def analizza_performance_squadra_gold(squadra_target, solo_gold=False):
    if not os.path.exists(FILE_DB_PRONOSTICI):
        st.warning("Cronologia pronostici non trovata.")
        return
    df_cron = pd.read_csv(FILE_DB_PRONOSTICI)
    df_v = df_cron[
        (df_cron["Risultato_Reale"] != "N/D")
        & (df_cron["PT_Reale"] != "N/D")
        & (df_cron["Partita"].str.contains(squadra_target, case=False, na=False))
    ].copy()
    if solo_gold and "Categoria" in df_v.columns:
        df_v = df_v[df_v["Categoria"] == "🏆 GOLD"]
    if df_v.empty:
        st.info(f"Nessun match terminato trovato per **{squadra_target}**.")
        return

    st.markdown(f"### 📊 Report: **{squadra_target}** ({len(df_v)} match)")
    stats = {k: [0, 0] for k in MERCATI_STATISTICHE}
    for _, row in df_v.iterrows():
        try:
            h, a = map(int, str(row["Risultato_Reale"]).split("-"))
            ph, pa = map(int, str(row["PT_Reale"]).split("-"))
            real_htft = f"{'1' if ph > pa else ('2' if pa > ph else 'X')}-{'1' if h > a else ('2' if a > h else 'X')}"
            for mercato, preso in valuta_mercati_riga(row, h, a, ph, pa, real_htft).items():
                stats[mercato][1] += 1
                if preso:
                    stats[mercato][0] += 1
        except Exception:
            continue

    keys = list(stats.keys())
    for i in range(0, len(keys), 3):
        cols = st.columns(3)
        for j in range(3):
            if i + j < len(keys):
                market = keys[i + j]
                v, t = stats[market]
                if t > 0:
                    wr = v / t
                    with cols[j]:
                        st.metric(market, f"{wr:.1%}", f"{v}/{t} presi", delta_color="normal" if wr < 0.75 else "off")
                        st.markdown("🏆 **GOLD**" if wr >= 0.75 else "➖")


def trova_super_squadre(soglia=0.85, min_match=2, mercato_filtro="Tutti", solo_gold=False):
    if not os.path.exists(FILE_DB_PRONOSTICI):
        st.warning("Cronologia pronostici non trovata.")
        return
    df_cron = pd.read_csv(FILE_DB_PRONOSTICI)
    df_v = df_cron[
        df_cron["Risultato_Reale"].notna()
        & df_cron["PT_Reale"].notna()
        & (df_cron["Risultato_Reale"].astype(str).str.strip() != "N/D")
        & (df_cron["PT_Reale"].astype(str).str.strip() != "N/D")
    ].copy()
    if solo_gold and "Categoria" in df_v.columns:
        df_v = df_v[df_v["Categoria"] == "🏆 GOLD"]
    if df_v.empty:
        st.info("Nessun match terminato trovato nel database.")
        return

    stats_squadre = {}
    for _, row in df_v.iterrows():
        try:
            partita = str(row["Partita"])
            if " vs " not in partita:
                continue
            casa, fuori = [x.strip() for x in partita.split(" vs ", 1)]
            lega = row.get("League", "N.D.")
            for team in (casa, fuori):
                stats_squadre.setdefault(team, {"Lega": lega, "Stats": {k: [0, 0] for k in MERCATI_STATISTICHE}})
            h, a = map(int, str(row["Risultato_Reale"]).split("-"))
            ph, pa = map(int, str(row["PT_Reale"]).split("-"))
            real_htft = f"{'1' if ph > pa else ('2' if pa > ph else 'X')}-{'1' if h > a else ('2' if a > h else 'X')}"
            esiti = valuta_mercati_riga(row, h, a, ph, pa, real_htft)
            for t in (casa, fuori):
                for market, is_won in esiti.items():
                    stats_squadre[t]["Stats"][market][1] += 1
                    if is_won:
                        stats_squadre[t]["Stats"][market][0] += 1
        except Exception:
            continue

    risultati = []
    for team, data in stats_squadre.items():
        for market, (v, t) in data["Stats"].items():
            if mercato_filtro != "Tutti" and market != mercato_filtro:
                continue
            if t >= min_match and (v / t) >= soglia:
                risultati.append({
                    "Squadra": team, "Lega": data["Lega"], "Pronostico": market,
                    "Percentuale YTD": v / t, "Presi/Totali": f"{v}/{t}",
                })

    if risultati:
        df_ris = pd.DataFrame(risultati).sort_values(by=["Percentuale YTD", "Squadra"], ascending=[False, True])
        df_ris["Percentuale YTD"] = df_ris["Percentuale YTD"].apply(lambda x: f"{x:.1%}")
        st.success(f"🎯 Trovate {len(df_ris)} combinazioni d'oro (≥ {soglia*100:.0f}%)!")
        st.dataframe(df_ris, use_container_width=True, hide_index=True)
        st.download_button(
            "📥 Esporta Lista Super Squadre (CSV)",
            data=df_ris.to_csv(index=False).encode("utf-8"),
            file_name=f"Delphi_Super_Squadre_{mercato_filtro.replace(' ', '_').replace('/', '')}.csv",
            mime="text/csv",
            use_container_width=True,
        )
    else:
        st.info(f"🧊 Nessuna statistica per '{mercato_filtro}' supera la soglia dell'{soglia*100:.0f}% con almeno {min_match} match.")


def highlight_winners(row):
    colors = [""] * len(row)
    if row.get("Risultato_Reale") == "N/D" or pd.isna(row.get("Risultato_Reale")):
        return colors
    try:
        h, a = map(int, str(row["Risultato_Reale"]).split("-"))
        ph, pa = map(int, str(row["PT_Reale"]).split("-"))
        real_htft = f"{'1' if ph > pa else ('2' if pa > ph else 'X')}-{'1' if h > a else ('2' if a > h else 'X')}"
        green = "background-color: #d4edda; color: #155724; font-weight: bold"
        cols_list = list(row.index)
        checks = [
            ("1X2", lambda: check_1x2(row["1X2"], h, a)),
            ("1X2 1°T", lambda: check_1x2(row.get("1X2 1°T", "N/D"), ph, pa)),
            ("Esito HT/FT", lambda: str(row.get("Esito HT/FT", "N/D")).replace("/", "-") == real_htft),
            ("U/O 2.5", lambda: check_uo(row["U/O 2.5"], h, a)),
            ("G/NG", lambda: check_gng(row["G/NG"], h, a)),
            ("SGF", lambda: check_in_list(row["SGF"], h + a)),
            ("SGC", lambda: check_in_list(row["SGC"], h)),
            ("SGO", lambda: check_in_list(row["SGO"], a)),
            ("Top 6 RE Finali", lambda: check_in_list(row["Top 6 RE Finali"], row["Risultato_Reale"])),
            ("Top 3 RE 1°T", lambda: check_in_list(row["Top 3 RE 1°T"], f"{ph}-{pa}")),
            ("Top 3 HT/FT", lambda: check_in_list(row["Top 3 HT/FT"], real_htft)),
            ("MPG Top 2", lambda: check_mpg_top2(row.get("MPG Top 2", "N/D"), h, a, ph, pa)),
            ("MUG Top 2", lambda: check_mug_top2(row.get("MUG Top 2", "N/D"), h, a, ph, pa)),
        ]
        for col_name, cond in checks:
            if col_name in cols_list and cond():
                colors[cols_list.index(col_name)] = green
    except Exception:
        pass
    return colors


# --- 6. UI ---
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
            df_segnali = pd.DataFrame(segnali_trovati)
            st.success(f"🎯 Trovate {len(segnali_trovati)} opportunità ad altissima affidabilità nei prossimi {giorni_radar} giorni!")
            st.dataframe(df_segnali, use_container_width=True, hide_index=True)
            st.download_button(
                "📥 Esporta Segnali (CSV)",
                data=df_segnali.to_csv(index=False).encode("utf-8"),
                file_name=f"Delphi_Gold_{date.today().strftime('%Y-%m-%d')}_Prossimi_{giorni_radar}gg.csv",
                mime="text/csv",
                use_container_width=True,
            )
        else:
            st.info(f"🧊 Il palinsesto dei prossimi {giorni_radar} giorni non presenta match >85% nei campionati Gold.")

    st.divider()
    st.subheader("🌍 Top 15 Europa (Pronostici Più Probabili)")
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
                "📥 Esporta Top 15 Europa (CSV)",
                data=df_top15_eu.to_csv(index=False).encode("utf-8"),
                file_name=f"Delphi_Top15_Europa_{date.today()}.csv",
                mime="text/csv",
                use_container_width=True,
            )
        else:
            st.info("Nessun match europeo trovato nella finestra selezionata.")

    st.divider()
    st.header("🎯 Analisi Singolo Match")
    sq = st.text_input("🔍 Inserisci Squadra")
    st.session_state.setdefault("dati_acquisiti", False)
    st.session_state.setdefault("squadra_precedente", "")

    if sq != st.session_state["squadra_precedente"]:
        st.session_state["dati_acquisiti"] = False
        st.session_state["pronostico_corrente"] = None
        st.session_state["squadra_precedente"] = sq

    if sq and not st.session_state.get("dati_acquisiti", False):
        if st.button("📊 Acquisisci dati della partita", use_container_width=True):
            d_temp = esegui_analisi(sq)
            if d_temp:
                st.session_state["dati_temp"] = d_temp
                st.session_state["dati_acquisiti"] = True
                st.rerun()
            else:
                st.error("Squadra non trovata.")

    if st.session_state.get("dati_acquisiti"):
        d = st.session_state["dati_temp"]
        st.success(f"✅ Dati acquisiti per {d['Partita']}")
        search_query = f"Formazione {sq} nella partita del {d['Data']}"
        st.markdown(f"👉 [**Controlla Formazione e Assenti per il {d['Data']}**](https://www.google.com/search?q={search_query.replace(' ', '+')}&tbm=nws)")
        st.divider()

        col_p1, col_p2 = st.columns(2)
        with col_p1:
            pen_h = st.select_slider("**Potenza Attacco Squadra Casa**", options=[0.7, 0.75, 0.8, 0.85, 0.9, 0.95, 1.0], value=1.0)
            is_big_match = st.toggle("🔥🔥🔥 Filtro Big Match/Derby 🔥🔥🔥")
        with col_p2:
            pen_a = st.select_slider("**Potenza Attacco Squadra Ospite**", options=[0.7, 0.75, 0.8, 0.85, 0.9, 0.95, 1.0], value=1.0)

        if st.button("🎯 Genera Pronostico", type="primary", use_container_width=True):
            st.session_state["pronostico_corrente"] = esegui_analisi(sq, pen_h, pen_a, is_big_match)
            st.rerun()

        if st.session_state.get("pronostico_corrente"):
            d = st.session_state["pronostico_corrente"]
            df_calcio = pd.read_csv(FILE_DB_CALCIO)
            casa_nome, fuori_nome = d["casa_nome"], d["fuori_nome"]

            col_logo_casa, col_logo_fuori, _ = st.columns([1, 1, 3])
            with col_logo_casa:
                if d.get("logo_casa"):
                    st.image(d["logo_casa"], width=120)
            with col_logo_fuori:
                if d.get("logo_fuori"):
                    st.image(d["logo_fuori"], width=120)

            st.header(f"🏟️ **{d['Partita']}**")
            st.subheader(f"🏆 Lega: {d.get('League', 'N.D.')}")
            st.subheader(f"📅 Data: {d['Data']} ore {d['Ora']}")

            if d.get("is_big_match"):
                st.warning("🛡️ **Filtro Big Match Attivo**: probabile partita molto tattica")
            if d.get("is_fine_stagione"):
                st.error("🌪️ **ALLERTA FINE STAGIONE:** Rush finale di campionato.")
            if not d.get("rodaggio_completato", True):
                st.error("⚠️ **ATTENZIONE: Campionato in fase iniziale.**")

            st.info(f"🧠 **Insight Delphi:** {d.get('market_advice', '')}")
            fiducia_val = int(str(d["Fiducia"]).replace("%", ""))
            if fiducia_val >= 60:
                st.success(f"🔥 **FIDUCIA ALTA ({fiducia_val}%)**: Ottima affidabilità per 1X2 e Risultati Esatti.")
            elif fiducia_val < 50:
                st.warning(f"🧊 **Fiducia Bassa ({fiducia_val}%)**: Match altamente imprevedibile.")

            c_trend1, c_trend2 = st.columns(2)
            with c_trend1:
                st.markdown(f"**Forma {casa_nome}:** {d['Trend_Casa']}")
                st.caption(f"Incidenza: {d['Forma_H']}x | 🎯 xG: {d.get('xg_casa', 'N/D')}")
            with c_trend2:
                st.markdown(f"**Forma {fuori_nome}:** {d['Trend_Fuori']}")
                st.caption(f"Incidenza: {d['Forma_A']}x | 🎯 xG: {d.get('xg_fuori', 'N/D')}")

            if controlla_fatica(df_calcio, casa_nome, d["Data"]):
                st.error(f"⚠️ **{casa_nome} ha giocato meno di 72h fa!**")
            if controlla_fatica(df_calcio, fuori_nome, d["Data"]):
                st.error(f"⚠️ **{fuori_nome} ha giocato meno di 72h fa!**")

            st.divider()
            c_inf1, c_inf2 = st.columns(2)
            with c_inf1:
                st.info(f"👮 **Arbitro**: {d.get('arbitro', 'N.D.')}  |  **Impatto**: {d.get('molt_arbitro', 1.0)}x")
            with c_inf2:
                st.info(f"⏳ **Gol nel finale: {d['lg']:.2f}**")
            if d["lg"] > 1.2:
                st.error("🔥🔥🔥 **POSSIBILE GOL NEL FINALE (80+ MINUTO)**")

            st.divider()
            st.subheader("⏱️ Analisi Tempi (Distribuzione Gol)")
            ct1, ct2 = st.columns(2)
            with ct1:
                st.write(f"**{casa_nome}**")
                st.progress(d["dist_1t_h"] / 100, text=f"1° Tempo: {d['dist_1t_h']}%")
                st.progress(d["dist_2t_h"] / 100, text=f"2° Tempo: {d['dist_2t_h']}%")
            with ct2:
                st.write(f"**{fuori_nome}**")
                st.progress(d["dist_1t_a"] / 100, text=f"1° Tempo: {d['dist_1t_a']}%")
                st.progress(d["dist_2t_a"] / 100, text=f"2° Tempo: {d['dist_2t_a']}%")

            st.divider()
            c1, cx, c2 = st.columns(3)
            with c1: st.success(f"**ESITO 1:**\n📈 Prob: {d['p1']:.1%}\n💰 Quota: {stima_quota(d['p1'])}")
            with cx: st.success(f"**ESITO X:**\n📈 Prob: {d['px']:.1%}\n💰 Quota: {stima_quota(d['px'])}")
            with c2: st.success(f"**ESITO 2:**\n📈 Prob: {d['p2']:.1%}\n💰 Quota: {stima_quota(d['p2'])}")

            st.divider()
            c_1t, c_htft = st.columns(2)
            with c_1t: st.info(f"**ESITO 1X2 (1° TEMPO): {d['1X2 1°T']}**\n\n📈 Prob: {d['p_1t_max']:.1%} | 💰 Quota: {stima_quota(d['p_1t_max'])}")
            with c_htft: st.info(f"**PARZIALE/FINALE: {d['Esito HT/FT']}**\n\n📈 Prob: {d['p_htft_max']:.1%} | 💰 Quota: {stima_quota(d['p_htft_max'])}")

            st.divider()
            col_uo, col_gng = st.columns(2)
            p_over, p_nogol = 1 - d["pu"], 1 - d["pg"]
            with col_uo: st.warning(f"**UNDER 2.5:** 📈 {d['pu']:.1%} (Q: {stima_quota(d['pu'])})\n\n**OVER 2.5:** 📈 {p_over:.1%} (Q: {stima_quota(p_over)})")
            with col_gng: st.warning(f"**GOL:** 📈 {d['pg']:.1%} (Q: {stima_quota(d['pg'])})\n\n**NOGOL:** 📈 {p_nogol:.1%} (Q: {stima_quota(p_nogol)})")

            st.divider()
            cr1, cr2, cr3 = st.columns(3)
            with cr1: st.error(f"🎯 **SOMMA GOL FINALE (Top 3)**\n\n{d['SGF']}")
            with cr2: st.error(f"🏠 **SOMMA GOL CASA (Top 2)**\n\n{d['SGC']}")
            with cr3: st.error(f"🚀 **SOMMA GOL OSPITE (Top 2)**\n\n{d['SGO']}")

            st.divider()
            cfe1, cfe2 = st.columns([7, 5])
            with cfe1: st.success(f"🏁 **RE FINALI (Top 6)**\n\n{d['Top 6 RE Finali']}")
            with cfe2: st.success(f"⏱️ **RE 1° TEMPO (Top 3)**\n\n{d['Top 3 RE 1°T']}")

            st.divider()
            c_mpg, c_mug = st.columns(2)
            with c_mpg: st.info(f"⚡ **MPG (Top 2 Fasce)**\n\n{d.get('MPG Top 2', 'N.D.')}")
            with c_mug: st.info(f"🏁 **MUG (Top 2 Fasce)**\n\n{d.get('MUG Top 2', 'N.D.')}")

            st.divider()
            st.subheader("🧮 Calcolatore Criterio di Kelly (Value Bet)")
            kelly_options = {
                "1X2 - Segno 1": d["p1"], "1X2 - Segno X": d["px"], "1X2 - Segno 2": d["p2"],
                "Over 2.5": 1 - d["pu"], "Under 2.5": d["pu"], "Gol": d["pg"], "NoGol": 1 - d["pg"],
            }
            for item in sorted(d.get("raw_re_fin", []), key=lambda x: x["p"], reverse=True)[:6]:
                kelly_options[f"Risultato Esatto {item['s']}"] = item["p"]
            for item in sorted(d.get("raw_re_1t", []), key=lambda x: x["p"], reverse=True)[:3]:
                kelly_options[f"Risultato 1° Tempo {item['s']}"] = item["p"]

            col_k1, col_k2, col_k3 = st.columns(3)
            with col_k1: mercato_scelto = st.selectbox("Seleziona Mercato", list(kelly_options.keys()), key="kelly_mercato")
            with col_k2: quota_reale = st.number_input("Quota Reale Bookmaker", min_value=1.01, max_value=200.0, value=2.00, step=0.05, key="kelly_quota")
            with col_k3:
                prob_mappata = kelly_options[mercato_scelto]
                ev = (prob_mappata * quota_reale) - 1.0
                pct_kelly = calcola_criterio_kelly(prob_mappata, quota_reale, frazione=0.25)
                if ev > 0:
                    st.success(f"✅ **VALUE BET!** (EV: +{ev*100:.1f}%)")
                    st.metric("Puntata Consigliata", f"{pct_kelly}% del Bankroll")
                else:
                    st.warning(f"❌ **NO VALUE** (EV: {ev*100:.1f}%)")
                    st.metric("Puntata Consigliata", "0.0% (Salta)")

            if st.button("💾 Salva in Cronologia", use_container_width=True):
                df_c = pd.read_csv(FILE_DB_CALCIO)
                f_h = controlla_fatica(df_c, d["casa_nome"], d["Data"])
                f_a = controlla_fatica(df_c, d["fuori_nome"], d["Data"])
                d["Fatica"] = "SÌ" if (f_h or f_a) else "NO"
                if salva_completo_in_locale(d):
                    st.toast("Salvato con successo!", icon="✅")
                    time.sleep(1)
                    st.rerun()

            try:
                pdf_bytes = genera_pdf_pronostico(d)
                st.download_button(
                    "🖨️ Scarica PDF per Stampa",
                    data=pdf_bytes,
                    file_name=f"Delphi_Report_{d['Partita'].replace(' ', '_')}.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                )
            except Exception as e:
                st.error(f"Errore nella creazione del PDF: {e}")

with tab2:
    st.header("📜 Cronologia")
    if os.path.exists(FILE_DB_PRONOSTICI):
        df_cronologia = pd.read_csv(FILE_DB_PRONOSTICI)
        if not df_cronologia.empty:
            df_cronologia = df_cronologia.drop_duplicates(subset=["Data", "Partita"], keep="last")
            st.download_button(
                "📥 Salva Pronostici",
                data=df_cronologia.to_csv(index=False).encode("utf-8"),
                file_name=f"pronostici_backup_{date.today()}.csv",
                mime="text/csv",
                use_container_width=True,
            )
            date_disponibili = ["Tutte"] + sorted(df_cronologia["Data"].unique(), reverse=True)
            col_filt, col_agg = st.columns([3, 1])
            with col_filt: data_scelta = st.selectbox("📅 Filtra per data:", date_disponibili)
            with col_agg:
                st.write("")
                st.write("")
                if st.button("🔄 Verifica i pronostici", use_container_width=True):
                    with st.spinner("Aggiornamento..."):
                        aggiorna_risultati_pronostici()
                        st.rerun()
            df_da_mostrare = df_cronologia if data_scelta == "Tutte" else df_cronologia[df_cronologia["Data"] == data_scelta]
            st.dataframe(df_da_mostrare.style.apply(highlight_winners, axis=1), use_container_width=True, hide_index=True)
        else:
            st.info("📭 Nessun dato in cronologia.")
    else:
        st.info("📭 Nessun dato in cronologia.")

with tab3:
    st.header("📊 Performance Delphi")
    toggle_gold = st.toggle("🏆 Isola solo Segnali GOLD (Fiducia ≥ 85%)", value=False)
    opzioni_camp = ["TUTTI", "Serie A", "Premier League", "Championship", "La Liga", "Bundesliga", "Ligue 1", "Primeira Liga", "Eredivisie", "UEFA Champions League", "Serie A Brasile"]
    scelta_camp = st.selectbox("Seleziona Campionato:", opzioni_camp, index=0)
    if st.button("Analizza Campionato", type="primary"):
        analizza_performance_campionato(scelta_camp, solo_gold=toggle_gold)

    st.divider()
    if os.path.exists(FILE_DB_PRONOSTICI):
        df_cron = pd.read_csv(FILE_DB_PRONOSTICI)
        squadre = sorted({t.strip() for p in df_cron["Partita"].dropna() if " vs " in str(p) for t in str(p).split(" vs ")})
        if squadre:
            scelta_sq = st.selectbox("Seleziona la Squadra:", squadre)
            if st.button(f"Analizza precisione {scelta_sq}", type="primary"):
                analizza_performance_squadra_gold(scelta_sq, solo_gold=toggle_gold)

    st.divider()
    col_soglia, col_match, col_mercato = st.columns(3)
    with col_soglia: soglia_input = st.number_input("Soglia % YTD", min_value=50, max_value=100, value=85, step=5)
    with col_match: min_match_input = st.number_input("Minimo match salvati", min_value=1, max_value=40, value=5, step=1)
    with col_mercato: mercato_input = st.selectbox("Filtra per Pronostico", ["Tutti"] + MERCATI_STATISTICHE)
    if st.button("🚀 Estrai Lista Top Squadre", type="primary", use_container_width=True):
        trova_super_squadre(soglia=soglia_input / 100, min_match=min_match_input, mercato_filtro=mercato_input, solo_gold=toggle_gold)

with tab4:
    if st.button("🌐 Aggiorna tutti i Dati"):
        with st.spinner("Aggiornamento database calcio e storico minuti gol in corso..."):
            aggiorna_database_calcio()
            aggiorna_database_minuti_gol(stagione="2026", forza_aggiornamento=True, mostra_anteprima=True)

    st.markdown("---")
    col_giorni, col_genera = st.columns([1, 2])
    with col_giorni: giorni_massivi = st.number_input("Quanti giorni in avanti?", min_value=1, max_value=14, value=7)
    with col_genera:
        st.write("")
        st.write("")
        if st.button("🚀 Genera e Salva Pronostici Massivi", type="primary", use_container_width=True):
            genera_pronostici_massivi(giorni_massivi)

    st.markdown("---")
    uploaded_xg = st.file_uploader("Carica file CSV xG", type=["csv"], key="upload_xg_csv")
    if uploaded_xg is not None:
        df_xg_up = pd.read_csv(uploaded_xg, sep=None, engine="python", encoding="utf-8-sig")
        df_xg_up.columns = [str(c).strip() for c in df_xg_up.columns]
        if all(c in df_xg_up.columns for c in ["Squadra", "xG_Fatti", "xG_Subiti"]) and st.button("💾 Salva Cache xG", use_container_width=True):
            df_xg_up.to_csv(FILE_DB_XG, index=False)
            st.session_state["xg_mem_cache"] = {}
            st.session_state["xg_remote_disabled"] = False
            st.success(f"✅ Cache xG salvata ({len(df_xg_up)} squadre).")
            st.rerun()
