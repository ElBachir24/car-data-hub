"""Application Streamlit : scraping, données brutes, dashboard et formulaires d'évaluation."""
from datetime import date
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from database import TABLES, load_table, save_table
from scraper import browser_status, clean_dakar, clean_gaaraas, scrape_dakar_auto, scrape_gaaraas

# ------------------------------------------------------------------
# Paramètres à modifier
# ------------------------------------------------------------------
KOBO_URL = "https://ee.kobotoolbox.org/x/Ow6k1IBn"
GOOGLE_FORM_URL = "https://docs.google.com/forms/d/e/1FAIpQLSeXr2l9i2FmipeDpUfT4A51j5B9g_LrI2WLX2Ko-AorS2Az9A/viewform"

RAW_DIR = Path(__file__).parent / "data" / "raw"           # fichiers du Web Scraper (no-code)
RAW_FILES = {"Dakar-Auto": "dakar_auto_raw.csv", "Gaaraas": "gaaraas_raw.csv"}

TEAL, AMBER, NAVY = "#0F766E", "#F59E0B", "#1E3A5F"
PALETTE = [TEAL, AMBER, NAVY, "#14B8A6", "#EF4444", "#6366F1", "#84CC16", "#EC4899"]

st.set_page_config(page_title="Car Data Hub", page_icon="🚗", layout="wide",
                   initial_sidebar_state="collapsed")

# ------------------------------------------------------------------
# Design (CSS)
# ------------------------------------------------------------------
CSS = """
<style>
:root {--teal:#0F766E; --navy:#1E3A5F; --ink:#0F172A; --muted:#64748B; --line:#E2E8F0;}
#MainMenu, footer {visibility: hidden;}
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], [data-testid="collapsedControl"] {display: none;}
.stApp {background: radial-gradient(900px 420px at 90% -5%, #D5F2EC 0%, rgba(244,247,250,0) 65%), #F4F7FA;}
.block-container {padding-top: 4.6rem; max-width: 1250px;}
[data-testid="stHeader"] {background: rgba(244,247,250,.85); backdrop-filter: blur(6px);}

/* barre du haut */
.brand {display:flex; align-items:center; gap:.6rem; font-size:1.35rem; font-weight:800; color:var(--teal);}
.brand .logo {width:38px; height:38px; border-radius:11px; display:flex; align-items:center; justify-content:center;
    background:linear-gradient(135deg,#0F766E,#1E3A5F); font-size:1.1rem;}

/* bandeau */
.hero {background: linear-gradient(135deg,#0F766E 0%,#115E59 48%,#1E3A5F 100%); padding: 2.4rem 2.6rem;
    border-radius: 24px; margin: .8rem 0 1.6rem 0; box-shadow: 0 14px 34px rgba(15,118,110,.28); position: relative; overflow: hidden;}
.hero:after {content:""; position:absolute; right:-70px; top:-70px; width:260px; height:260px; border-radius:50%;
    background: rgba(255,255,255,.07);}
.hero h1 {color:#fff; font-size:2.2rem; margin:0; font-weight:800; letter-spacing:-.6px;}
.hero p {color:rgba(255,255,255,.9); margin:.55rem 0 0 0; font-size:1.05rem; max-width: 720px;}
.chips {margin-top:1.2rem; display:flex; flex-wrap:wrap; gap:.6rem;}
.chips span {background:rgba(255,255,255,.16); color:#fff; border:1px solid rgba(255,255,255,.28);
    padding:.35rem .9rem; border-radius:999px; font-size:.88rem; font-weight:600;}

/* titres de section */
.section-title {font-size:1.35rem; font-weight:800; color:var(--ink); margin:1.8rem 0 .15rem 0;}
.section-sub {color:var(--muted); margin-bottom:1rem; font-size:.97rem;}

/* cartes d'actions */
.card {background:#fff; border:1px solid var(--line); border-radius:18px; padding:1.3rem 1.4rem;
    box-shadow:0 2px 10px rgba(15,23,42,.05); min-height:190px; margin-bottom:.7rem; transition: transform .2s, box-shadow .2s;}
.card:hover {transform: translateY(-4px); box-shadow:0 12px 26px rgba(15,23,42,.10);}
.card .icon {width:46px; height:46px; border-radius:13px; display:flex; align-items:center; justify-content:center;
    font-size:1.35rem; background:linear-gradient(135deg,#CCFBF1,#E0F2FE); margin-bottom:.8rem;}
.card h4 {margin:0 0 .35rem 0; color:var(--ink); font-size:1.12rem; font-weight:700;}
.card p {color:#475569; margin:0; font-size:.93rem; line-height:1.5;}
.card .tag {display:inline-block; background:#CCFBF1; color:var(--teal); font-weight:700; font-size:.75rem;
    padding:.15rem .6rem; border-radius:999px; margin-bottom:.6rem;}

/* indicateurs */
[data-testid="stMetric"] {background:#fff; border:1px solid var(--line); border-left:5px solid var(--teal);
    border-radius:14px; padding:.9rem 1.1rem; box-shadow:0 2px 8px rgba(15,23,42,.05);}
[data-testid="stMetricLabel"] {color:var(--muted);}
[data-testid="stMetricValue"] {color:var(--ink); font-weight:800; font-size:1.65rem;}
[data-testid="stMetricValue"] > div {overflow:visible !important; text-overflow:clip !important; white-space:normal !important;}

/* technologies */
.stack {display:flex; flex-wrap:wrap; gap:.6rem; margin-top:.4rem;}
.stack span {background:#fff; border:1px solid var(--line); padding:.4rem 1rem; border-radius:999px;
    font-size:.88rem; font-weight:600; color:#334155; box-shadow:0 1px 4px rgba(15,23,42,.04);}

.stTabs [data-baseweb="tab-list"] {gap:.4rem;}
.stTabs [data-baseweb="tab"] {background:#fff; border-radius:10px 10px 0 0; padding:.5rem 1.2rem; font-weight:600;}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


# ------------------------------------------------------------------
# Fonctions utilitaires
# ------------------------------------------------------------------
def header(title, subtitle):
    st.markdown(f'<div class="hero"><h1>{title}</h1><p>{subtitle}</p></div>', unsafe_allow_html=True)


def section(title, subtitle=""):
    st.markdown(f'<div class="section-title">{title}</div><div class="section-sub">{subtitle}</div>',
                unsafe_allow_html=True)


def card(icon, title, text, tag=None):
    tag_html = f'<span class="tag">{tag}</span><br>' if tag else ""
    st.markdown(f'<div class="card"><div class="icon">{icon}</div>{tag_html}<h4>{title}</h4><p>{text}</p></div>',
                unsafe_allow_html=True)


def fmt(value, unit=""):
    """Nombre avec espaces comme séparateur de milliers."""
    if pd.isna(value):
        return "n/a"
    return f"{value:,.0f}".replace(",", " ") + unit


def fmt_money(value):
    """Prix compact : 5 200 000 devient '5,2 M F' (tient dans une carte)."""
    if pd.isna(value):
        return "n/a"
    if value >= 1e6:
        return f"{value / 1e6:.1f}".replace(".", ",") + " M F"
    return fmt(value, " F")


def fmt_year(value):
    return "n/a" if pd.isna(value) else f"{value:.0f}"


@st.cache_data(show_spinner=False)
def get_table(table):
    df = load_table(table)
    if "year" in df.columns:
        # les années impossibles (0, 3, 250...) deviennent des valeurs vides
        df["year"] = df["year"].where(df["year"].between(1950, date.today().year + 1))
    return df


def style_fig(fig, height=370):
    fig.update_layout(template="plotly_white", height=height, margin=dict(l=10, r=10, t=55, b=10),
                      title_font_size=16, font_family="sans-serif", legend_title_text="")
    return fig


def bar_top(df, col, title, top=10):
    counts = df[col].value_counts().head(top).reset_index()
    counts.columns = [col, "annonces"]
    fig = px.bar(counts.sort_values("annonces"), x="annonces", y=col, orientation="h",
                 title=title, color_discrete_sequence=[TEAL])
    return style_fig(fig)


def donut(df, col, title):
    counts = df[col].value_counts().reset_index()
    counts.columns = [col, "annonces"]
    fig = px.pie(counts, names=col, values="annonces", hole=0.55, title=title, color_discrete_sequence=PALETTE)
    return style_fig(fig)


def hist_price(df):
    d = df.assign(prix_millions=df["price"] / 1e6)
    fig = px.histogram(d, x="prix_millions", nbins=30, title="Distribution des prix",
                       labels={"prix_millions": "Prix (millions F CFA)"}, color_discrete_sequence=[AMBER])
    fig.update_layout(yaxis_title="Annonces", bargap=0.05)
    return style_fig(fig)


def median_price_by_brand(df):
    top = df["brand"].value_counts().head(10).index
    g = df[df["brand"].isin(top)].groupby("brand")["price"].median().sort_values().reset_index()
    g["prix_millions"] = g["price"] / 1e6
    fig = px.bar(g, x="prix_millions", y="brand", orientation="h", title="Prix médian par marque (top 10)",
                 labels={"prix_millions": "Prix médian (millions F CFA)", "brand": ""},
                 color_discrete_sequence=[NAVY])
    return style_fig(fig)


def year_trend(df):
    c = df.dropna(subset=["year"])
    c = c[c["year"] >= 2000].groupby("year").size().reset_index(name="annonces")
    fig = px.area(c, x="year", y="annonces", title="Annonces selon l'année du véhicule",
                  labels={"year": "Année"}, color_discrete_sequence=[AMBER])
    return style_fig(fig)


def scatter(df, x, title, color=None):
    d = df.dropna(subset=[x, "price"]).assign(prix_millions=lambda t: t["price"] / 1e6)
    if len(d) > 4000:                                   # trop de points = graphique lent
        d = d.sample(4000, random_state=1)
        title += " (échantillon de 4 000 annonces)"
    fig = px.scatter(d, x=x, y="prix_millions", color=color, opacity=0.65, title=title,
                     hover_data=["brand", "model"], color_discrete_sequence=PALETTE,
                     labels={"prix_millions": "Prix (millions F CFA)"})
    return style_fig(fig)


def filters(df, key):
    """Filtres du dashboard : marque, année, prix extrêmes."""
    with st.container(border=True):
        c1, c2, c3 = st.columns([2, 2, 1.4])
        brands = c1.multiselect("Marque", sorted(df["brand"].dropna().unique()), key=f"{key}_brand",
                                placeholder="Toutes les marques")
        years = df["year"].dropna()
        if years.nunique() > 1:
            y_min, y_max = int(years.min()), int(years.max())
            y_range = c2.slider("Année", y_min, y_max, (y_min, y_max), key=f"{key}_year")
            if y_range != (y_min, y_max):               # on filtre seulement si le curseur a bougé
                df = df[df["year"].between(y_range[0], y_range[1])]
        hide_extreme = c3.checkbox("Masquer les prix extrêmes", value=True, key=f"{key}_extreme",
                                   help="Retire les 1 % de prix les plus élevés (valeurs aberrantes).")
    if brands:
        df = df[df["brand"].isin(brands)]
    if hide_extreme and df["price"].notna().any():
        # on garde les annonces sans prix, on retire seulement les prix trop élevés
        df = df[df["price"].isna() | (df["price"] <= df["price"].quantile(0.99))]
    return df


def goto(page):
    """Change de page (utilisé par les boutons de l'accueil)."""
    st.session_state["page"] = page


# ------------------------------------------------------------------
# Pages
# ------------------------------------------------------------------
def page_home():
    dak, gaa = get_table(TABLES["Dakar-Auto"]), get_table(TABLES["Gaaraas"])
    total = len(dak) + len(gaa)
    n_brands = dak["brand"].nunique() if not dak.empty else 0

    chips = (f"<span>{fmt(total)} annonces collectées</span><span>{n_brands} marques</span>"
             "<span>2 sources</span><span>Données mises à jour par scraping</span>")
    st.markdown(f"""<div class="hero"><h1>Car Data Hub</h1>
        <p>Collecte, nettoyage et analyse des annonces de voitures au Sénégal. Tout ce que tu peux faire
        avec l'application est juste en dessous.</p><div class="chips">{chips}</div></div>""",
                unsafe_allow_html=True)

    section("Ce que tu peux faire ici", "Clique sur une carte pour ouvrir la page correspondante.")
    items = [("🔎", "Scraper des données", "Lance un scraping Selenium sur plusieurs pages et enregistre le résultat dans la base SQL.", "Scraper des données"),
             ("📥", "Données brutes", "Télécharge les données non nettoyées collectées avec l'outil no-code Web Scraper.", "Données brutes"),
             ("📊", "Dashboard", "Explore les données nettoyées : prix, marques, années, transmissions et plus.", "Dashboard"),
             ("📝", "Évaluation", "Donne ton avis sur l'application avec le formulaire Kobo ou Google Forms.", "Évaluation")]
    for col, (icon, title, text, target) in zip(st.columns(4), items):
        with col:
            card(icon, title, text)
            st.button("Ouvrir", key=f"open_{target}", on_click=goto, args=(target,), type="primary", width="stretch")

    section("Aperçu des données", "Un résumé de ce que contient la base de données.")
    k = st.columns(4)
    k[0].metric("Annonces Dakar-Auto", fmt(len(dak)))
    k[1].metric("Annonces Gaaraas", fmt(len(gaa)))
    k[2].metric("Marques (Dakar-Auto)", fmt(n_brands))
    k[3].metric("Prix médian (Dakar-Auto)", fmt_money(dak["price"].median() if not dak.empty else None))
    if dak.empty:
        st.info("La base est vide pour le moment. Ouvre la page Scraper des données pour collecter des annonces.")
    else:
        c1, c2 = st.columns(2)
        c1.plotly_chart(bar_top(dak, "brand", "Marques les plus présentes (Dakar-Auto)", top=8), width="stretch")
        c2.plotly_chart(year_trend(dak), width="stretch")

    section("Technologies utilisées")
    st.markdown('<div class="stack"><span>Selenium</span><span>Web Scraper (no-code)</span><span>pandas</span>'
                '<span>SQLite</span><span>Plotly</span><span>Streamlit</span><span>Kobo</span>'
                '<span>Google Forms</span></div>', unsafe_allow_html=True)


def page_scrape():
    header("Scraper des données", "Choisis une source et un nombre de pages. Les données sont nettoyées "
                                  "puis enregistrées dans la base SQL.")
    source = st.radio("Source", list(TABLES), horizontal=True)
    max_pages = 2780 if source == "Dakar-Auto" else 100
    c1, c2 = st.columns(2)
    nb_pages = c1.number_input("Nombre de pages à scraper", min_value=1, max_value=max_pages, value=3, step=1)
    mode_label = c2.radio("Enregistrement dans la base", ["Remplacer les données", "Ajouter aux données existantes"],
                          index=1)
    minutes = max(1, round(nb_pages * 4 / 60))
    st.caption(f"Durée estimée : environ {minutes} min. Pour tester, commence avec 2 ou 3 pages.")
    with st.expander("Diagnostic du navigateur"):
        st.caption("Sur le serveur, chromium et chromedriver doivent afficher un chemin (par exemple /usr/bin/chromium).")
        st.json(browser_status())

    if st.button("Lancer le scraping", type="primary"):
        progress = st.progress(0.0, text="Démarrage du navigateur...")

        def on_progress(page, total, n_rows):
            progress.progress(page / total, text=f"Page {page} sur {total} : {n_rows} annonces collectées")

        try:
            if source == "Dakar-Auto":
                raw = scrape_dakar_auto(int(nb_pages), on_progress)
                clean = clean_dakar(raw)
            else:
                raw = scrape_gaaraas(int(nb_pages), on_progress)
                clean = clean_gaaraas(raw)
        except Exception as e:
            progress.empty()
            st.error(f"Le scraping a échoué : {e}")
            return
        progress.empty()
        if raw.empty:
            st.warning("Aucune annonce collectée. Le site a peut-être changé ou bloqué la connexion.")
            return
        mode = "append" if mode_label.startswith("Ajouter") else "replace"
        total = save_table(clean, TABLES[source], mode)
        st.cache_data.clear()
        st.session_state["last_scrape"] = (source, raw, clean, total)

    if "last_scrape" in st.session_state:
        src, raw, clean, total = st.session_state["last_scrape"]
        st.success(f"Scraping terminé pour {src} : les données sont enregistrées dans la base.")
        m = st.columns(3)
        m[0].metric("Annonces collectées", fmt(len(raw)))
        m[1].metric("Après nettoyage", fmt(len(clean)))
        m[2].metric("Total dans la table", fmt(total))
        st.dataframe(clean, width="stretch", hide_index=True)
        st.download_button("Télécharger les données nettoyées (CSV)", clean.to_csv(index=False).encode("utf-8"),
                           file_name=f"{src.lower().replace('-', '_')}_clean.csv", mime="text/csv")


def page_raw():
    header("Données brutes", "Données non nettoyées, collectées avec l'extension Chrome Web Scraper (no-code).")
    cols = st.columns(2)
    for col, (source, filename) in zip(cols, RAW_FILES.items()):
        path = RAW_DIR / filename
        with col:
            with st.container(border=True):
                st.subheader(source)
                if path.exists():
                    df = pd.read_csv(path)
                    st.caption(f"{len(df)} lignes, {df.shape[1]} colonnes")
                    st.dataframe(df.head(8), width="stretch", hide_index=True)
                    st.download_button(f"Télécharger {filename}", path.read_bytes(), file_name=filename,
                                       mime="text/csv", type="primary", key=f"dl_{source}")
                else:
                    st.warning(f"Fichier introuvable : data/raw/{filename}")


def render_dashboard(df, source):
    if df.empty:
        st.info(f"Aucune donnée pour {source}. Lance d'abord un scraping dans la page Scraper.")
        return
    df = filters(df, source)
    if df.empty:
        st.warning("Aucune annonce ne correspond à ces filtres.")
        return

    k = st.columns(5)
    k[0].metric("Annonces", fmt(len(df)))
    k[1].metric("Prix médian", fmt_money(df["price"].median()))
    k[2].metric("Prix moyen", fmt_money(df["price"].mean()))
    k[3].metric("Année moyenne", fmt_year(df["year"].mean()))
    k[4].metric("Kilométrage médian", fmt(df["mileage"].median(), " km"))
    st.write("")

    r1 = st.columns(2)
    r1[0].plotly_chart(bar_top(df, "brand", "Marques les plus présentes"), width="stretch")
    r1[1].plotly_chart(hist_price(df), width="stretch")

    r2 = st.columns(2)
    r2[0].plotly_chart(median_price_by_brand(df), width="stretch")
    if source == "Dakar-Auto":
        r2[1].plotly_chart(scatter(df, "year", "Prix selon l'année", color="condition"), width="stretch")
        r3 = st.columns(3)
        r3[0].plotly_chart(donut(df.dropna(subset=["transmission"]), "transmission", "Transmission"), width="stretch")
        r3[1].plotly_chart(donut(df.dropna(subset=["fuel"]), "fuel", "Carburant"), width="stretch")
        r3[2].plotly_chart(bar_top(df, "category", "Catégories de véhicules", top=8), width="stretch")
        st.plotly_chart(bar_top(df, "owner", "Vendeurs les plus actifs", top=10), width="stretch")
    else:
        r2[1].plotly_chart(scatter(df, "mileage", "Prix selon le kilométrage"), width="stretch")
        r3 = st.columns(2)
        r3[0].plotly_chart(donut(df.dropna(subset=["gearbox"]), "gearbox", "Type de boîte"), width="stretch")
        r3[1].plotly_chart(bar_top(df.dropna(subset=["region"]), "region", "Régions de vente", top=8), width="stretch")

    st.markdown("#### Données filtrées")
    config = {}
    if "img_link" in df.columns:
        config["img_link"] = st.column_config.ImageColumn("Image")
    if len(df) > 1000:
        st.caption(f"Aperçu des 1 000 premières lignes sur {fmt(len(df))}. Le CSV contient toutes les lignes filtrées.")
    st.dataframe(df.head(1000), width="stretch", hide_index=True, column_config=config)
    st.download_button("Télécharger les données filtrées (CSV)", df.to_csv(index=False).encode("utf-8"),
                       file_name=f"{source.lower().replace('-', '_')}_filtre.csv", mime="text/csv",
                       key=f"dl_filtered_{source}")


def page_dashboard():
    header("Dashboard", "Analyse des données nettoyées avec Selenium et stockées dans la base SQL.")
    tabs = st.tabs(list(TABLES))
    for tab, (source, table) in zip(tabs, TABLES.items()):
        with tab:
            render_dashboard(get_table(table), source)


def page_eval():
    header("Évaluation de l'application", "Ton avis nous aide à améliorer l'application. "
                                          "Le formulaire prend 5 à 10 minutes.")
    c1, c2 = st.columns(2)
    with c1:
        card("📝", "Formulaire Kobo", "Version du formulaire d'évaluation créée avec KoboToolbox.", tag="Kobo")
        st.write("")
        st.link_button("Ouvrir le formulaire Kobo", KOBO_URL, type="primary", width="stretch")
    with c2:
        card("📋", "Formulaire Google Forms", "Version du formulaire d'évaluation créée avec Google Forms.", tag="Google")
        st.write("")
        st.link_button("Ouvrir le formulaire Google Forms", GOOGLE_FORM_URL, type="primary", width="stretch")


# ------------------------------------------------------------------
# Navigation (barre en haut, toujours visible)
# ------------------------------------------------------------------
PAGES = {
    "Accueil": page_home,
    "Scraper des données": page_scrape,
    "Données brutes": page_raw,
    "Dashboard": page_dashboard,
    "Évaluation": page_eval,
}
if "page" not in st.session_state:
    st.session_state["page"] = "Accueil"

top = st.columns([1.2, 3.8], vertical_alignment="center")
top[0].markdown('<div class="brand"><div class="logo">🚗</div>Car Data Hub</div>', unsafe_allow_html=True)
top[1].segmented_control("Navigation", list(PAGES), key="page", label_visibility="collapsed")

PAGES[st.session_state.get("page") or "Accueil"]()
