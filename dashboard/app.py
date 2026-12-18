"""FAMM dashboard: weekly ASM detections for Ghana."""

import datetime as dt
import html
import math

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import famm_data as D
from famm_i18n import CITATION, DOI, LANGUAGES, translator

st.set_page_config(page_title="FAMM · ASM Monitor", page_icon="🛰️", layout="wide")

ACCENT = "#2dd4bf"
MUTED = "#8aa0bf"
GRID = "#1c2740"
ESRI = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
LABELS = ("https://server.arcgisonline.com/ArcGIS/rest/services/Reference/"
          "World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}")
GHANA = {"lat": 7.95, "lon": -1.03}
GAUL_REGION_COUNT = 10
MAP_CONFIG = {"scrollZoom": True, "displaylogo": False}

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=Source+Sans+3:wght@400;500;600&family=Archivo:wdth,wght@62..125,500..800&display=swap');
.stApp, .stApp p, .stApp label, .stApp input, .stApp button, .stApp li,
[data-baseweb="tab"], [data-testid="stWidgetLabel"], [data-testid="stCaptionContainer"] {
    font-family: 'Source Sans 3', sans-serif; }
.stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5 { font-family: 'Archivo', sans-serif; font-stretch:112%; letter-spacing: -.01em; }
[data-testid="stIconMaterial"] { font-family: 'Material Symbols Rounded' !important; }
/* Sidebar toggle: menu icon instead of the double arrow */
[data-testid="stSidebarCollapseButton"] [data-testid="stIconMaterial"],
[data-testid="stExpandSidebarButton"] [data-testid="stIconMaterial"] { font-size: 0 !important; }
[data-testid="stSidebarCollapseButton"] [data-testid="stIconMaterial"]::after,
[data-testid="stExpandSidebarButton"] [data-testid="stIconMaterial"]::after {
    content: "menu"; font-size: 22px; font-family: 'Material Symbols Rounded'; }
.block-container { padding-top: 1.6rem; max-width: 1400px; }
.brand h1 { font-family:'Archivo', sans-serif; font-stretch:112%; font-size:2.5rem; font-weight:700; margin:0; line-height:1.15; }
.sub { color:#8aa0bf; font-size:.95rem; margin:.2rem 0 1.1rem 0; }
.period { font-family:'IBM Plex Mono', monospace; font-size:.78rem; color:#2dd4bf; margin:.1rem 0 .8rem 0; }
.kpi { border:1px solid #1c2740; border-radius:10px; padding:12px 14px; height:100%;
       background:linear-gradient(180deg, #111a2e 0%, #0d1526 100%); }
.kpi .l { color:#8aa0bf; font-size:.68rem; text-transform:uppercase; letter-spacing:.09em; }
.kpi .v { font-family:'Archivo', sans-serif; font-stretch:112%; font-size:1.7rem; font-weight:600; margin-top:2px; }
.kpi .s { color:#6b7f9e; font-size:.72rem; font-family:'IBM Plex Mono', monospace; }
.info { cursor:help; color:#5b7090; margin-left:4px; font-size:.8rem; }
.legend { display:flex; gap:1rem; font-size:.78rem; color:#8aa0bf; margin:.2rem 0 .4rem 0; flex-wrap:wrap; }
.dot { display:inline-block; width:9px; height:9px; border-radius:50%; margin-right:5px; vertical-align:middle; }
.footer { margin-top:2.5rem; padding-top:.9rem; border-top:1px solid #1c2740;
          color:#6b7f9e; font-size:.72rem; line-height:1.6; }
.footer a { color:#8aa0bf; }
section[data-testid="stSidebar"] .scan { font-family:'IBM Plex Mono', monospace; font-size:.8rem; color:#c9d6ea; }
</style>
""", unsafe_allow_html=True)


# ── Data ─────────────────────────────────────────────────────────────────────
@st.cache_data(show_spinner=False)
def load_all(version):
    return D.assign_sites(D.load_detections()), D.load_runs()


@st.cache_data(show_spinner=False)
def site_table(version, region, start, end):
    """Sites over [start, end], with first flagged / weeks flagged from the full history."""
    df, _ = load_all(version)
    df = filter_region(df, region)
    history = D.summarise_sites(df)
    window = D.summarise_sites(df[(df["date"] >= start) & (df["date"] <= end)])
    if window.empty:
        return window
    hist = history.set_index("site_id")[["first_seen", "weeks_seen"]]
    window = window.drop(columns=["first_seen", "weeks_seen"]).join(hist, on="site_id")
    window["tier_rank"] = window["alert_level"].map(D.TIER_RANK)
    return window.sort_values(["tier_rank", "weeks_seen", "max_confidence"],
                              ascending=[True, False, False]).drop(columns="tier_rank")


@st.cache_data(show_spinner=False)
def overlay(name):
    if name == "rivers":
        return D.load_rivers()
    return D.load_geojson(D.ASSETS / f"{name}.geojson")


@st.cache_data(show_spinner=False)
def admin_names():
    """All 16 regions and 260 districts, whether or not they have detections."""
    regions = sorted(f["properties"]["name"] for f in overlay("regions")["features"])
    districts = pd.DataFrame([f["properties"] for f in overlay("districts")["features"]])
    return regions, districts.sort_values("name")


# The regions covering the paper's study area (99% of it), offered as one choice.
SOUTH_WEST = "south_west"
SOUTH_WEST_REGIONS = ["Western Region", "Western North Region", "Central Region", "Ashanti Region"]


def filter_region(df, region):
    if region is None or df.empty:
        return df
    return df[df["region"].isin(SOUTH_WEST_REGIONS if region == SOUTH_WEST else [region])]


# ── Display helpers ──────────────────────────────────────────────────────────
def info(text):
    return f'<span class="info" title="{html.escape(text)}">ⓘ</span>'


def kpis(items):
    cols = st.columns(len(items))
    for col, (label, value, sub, help_text) in zip(cols, items):
        col.markdown(f'<div class="kpi"><div class="l">{label}{info(help_text) if help_text else ""}</div>'
                     f'<div class="v">{value}</div><div class="s">{sub}</div></div>', unsafe_allow_html=True)


def period(text):
    st.markdown(f'<div class="period">{text}</div>', unsafe_allow_html=True)


def legend(extra=()):
    items = [f'<span><span class="dot" style="background:{D.TIER_COLOURS[t]}"></span>{t}</span>'
             for t in D.TIERS if t in tiers] + list(extra)
    st.markdown(f'<div class="legend">{"".join(items)}</div>', unsafe_allow_html=True)


def view_for(lat, lon):
    if len(lat) == 0:
        return GHANA, 5.8
    span = max(np.ptp(lat), np.ptp(lon), 0.05)
    zoom = min(max(math.log2(360 / span) - 0.9, 5.6), 12)
    return {"lat": float(np.mean([np.min(lat), np.max(lat)])),
            "lon": float(np.mean([np.min(lon), np.max(lon)]))}, zoom


def style_map(fig, center, zoom, basemap, lines=(), height=600):
    layers = []
    if basemap == "satellite":
        style = "white-bg"
        layers += [dict(below="traces", sourcetype="raster", source=[ESRI],
                        sourceattribution="Esri, Maxar, Earthstar Geographics"),
                   dict(below="traces", sourcetype="raster", source=[LABELS])]
    else:
        style = "carto-darkmatter"
    for geojson, colour, width in lines:
        if geojson:
            layers.append(dict(below="traces", sourcetype="geojson", source=geojson,
                               type="line", color=colour, line=dict(width=width)))
    fig.update_layout(
        map=dict(style=style, center=center, zoom=zoom, layers=layers),
        margin=dict(l=0, r=0, t=0, b=0), height=height, showlegend=False,
        paper_bgcolor="rgba(0,0,0,0)",
        hoverlabel=dict(bgcolor="#0d1526", bordercolor=ACCENT, font=dict(family="IBM Plex Mono", size=12)),
    )
    return fig


def site_traces(fig, sites, t, highlight_reserves, latest=None):
    if highlight_reserves:
        res = sites[sites["in_forest_reserve"]]
        fig.add_trace(go.Scattermap(lat=res["lat"], lon=res["lon"], mode="markers",
                                    marker=dict(size=32, color="#4ade80", opacity=0.5), hoverinfo="skip"))
    for tier in reversed(D.TIERS):
        s = sites[sites["alert_level"] == tier]
        if s.empty:
            continue
        new = (s["first_seen"] == latest) if latest else pd.Series(False, index=s.index)
        custom = np.stack([
            s["district"], s["region"], s["max_confidence"], s["first_seen"].astype(str), s["weeks_seen"],
            s["reserve_name"].replace("", t("not_in_reserve")),
            np.where(new, f"<b>{t('map_new')}</b><br>", ""),
        ], axis=-1)
        fig.add_trace(go.Scattermap(
            lat=s["lat"], lon=s["lon"], mode="markers", name=tier,
            marker=dict(size=9 + 2 * np.minimum(s["weeks_seen"], 6), color=D.TIER_COLOURS[tier], opacity=0.92),
            customdata=custom,
            hovertemplate=(f"%{{customdata[6]}}<b>{tier}</b> · {t('confidence')} %{{customdata[2]:.2f}}<br>"
                           f"{t('district')}: %{{customdata[0]}}, %{{customdata[1]}}<br>"
                           f"{t('first_seen')}: %{{customdata[3]}} · {t('weeks_seen')}: %{{customdata[4]}}<br>"
                           f"{t('forest_reserve')}: %{{customdata[5]}}<br>"
                           f"{t('coordinates')}: %{{lat:.5f}}, %{{lon:.5f}}<extra></extra>")))
    return fig


def sites_table(sites, t, n_scans):
    out = sites.copy()
    out["coordinates"] = [f"{la:.5f}, {lo:.5f}" for la, lo in zip(out["lat"], out["lon"])]
    out["reserve_name"] = out["reserve_name"].replace("", t("none"))
    out["river_km"] = (out["river_distance_m"] / 1000).round(1)
    cols = ["alert_level", "max_confidence", "maps_url", "coordinates", "district", "region",
            "first_seen", "last_seen", "weeks_seen", "reserve_name", "river_km"]
    st.dataframe(
        out[cols], hide_index=True, width="stretch",
        column_config={
            "alert_level": st.column_config.TextColumn(t("alert_level"), help=t("alert_level_help")),
            "max_confidence": st.column_config.ProgressColumn(
                t("max_confidence"), help=t("max_confidence_help"), min_value=0.3, max_value=1.0, format="%.2f"),
            "maps_url": st.column_config.LinkColumn(t("open_map"), help=t("open_map_help"), display_text="↗ open"),
            "coordinates": st.column_config.TextColumn(t("coordinates"), help=t("coordinates_help")),
            "district": t("district"), "region": t("region"),
            "first_seen": st.column_config.DateColumn(t("first_seen"), help=t("first_seen_help")),
            "last_seen": st.column_config.DateColumn(t("last_seen"), help=t("last_seen_help")),
            "weeks_seen": st.column_config.NumberColumn(t("weeks_seen"), help=t("weeks_seen_help", n=n_scans)),
            "reserve_name": st.column_config.TextColumn(t("forest_reserve"), help=t("forest_reserve_help")),
            "river_km": st.column_config.NumberColumn(t("river_km"), help=t("river_km_help"), format="%.1f"),
        })


def downloads(df, stem, t, kinds=("csv", "geojson", "kml")):
    makers = {"csv": (D.to_csv, "text/csv", t("download_csv"), None),
              "geojson": (D.to_geojson, "application/geo+json", t("download_geojson"), None),
              "kml": (D.to_kml, "application/vnd.google-earth.kml+xml", t("download_kml"), t("kml_help"))}
    cols = st.columns(len(kinds) + 2)
    for col, kind in zip(cols, kinds):
        make, mime, label, help_text = makers[kind]
        col.download_button(label, make(df), file_name=f"{stem}.{kind}", mime=mime, help=help_text,
                            width="stretch", disabled=df.empty, key=f"{stem}-{kind}")


def plot_layout(fig, height=320, legend=False):
    fig.update_layout(height=height, margin=dict(l=0, r=0, t=10, b=0),
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(color=MUTED, family="Source Sans 3"), showlegend=legend,
                      legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, traceorder="normal"),
                      xaxis=dict(gridcolor=GRID, zeroline=False), yaxis=dict(gridcolor=GRID, zeroline=False),
                      bargap=0.25)
    return fig


def heading(text, help_text=None):
    st.markdown(f"##### {text}{info(help_text) if help_text else ''}", unsafe_allow_html=True)


def footer(t):
    st.markdown(f'<div class="footer">{t("footer_cadence")} {t("footer_limits")}<br>{t("footer_sources")}<br>'
                f'{t("cite_as")}: {CITATION}. <a href="https://doi.org/{DOI}" target="_blank">'
                f'doi:{DOI}</a></div>', unsafe_allow_html=True)


def fmt(d):
    return f"{d:%d %b %Y}"


# ── Page ─────────────────────────────────────────────────────────────────────
@st.cache_data(ttl=600, show_spinner=False)
def current_version():
    """Re-checked every 10 minutes for a new pipeline run."""
    return D.data_version()


version = current_version()
df_all, runs = load_all(version)
all_regions, all_districts = admin_names()

with st.sidebar:
    lang = st.radio("Language / Kasa", list(LANGUAGES), format_func=lambda k: LANGUAGES[k][0], horizontal=True)
    t = translator(lang)
    region = st.selectbox(t("region"), [SOUTH_WEST, None] + all_regions,
                          format_func=lambda r: {SOUTH_WEST: t("south_west"), None: t("all_regions")}.get(r, r))
    if region != SOUTH_WEST and region not in SOUTH_WEST_REGIONS:
        st.caption(t("region_note"))
    tiers = st.pills(t("alert_levels_shown"), D.TIERS, selection_mode="multi", default=["HIGH"],
                     help=t("alert_levels_shown_help"))
    if not tiers:
        st.caption(t("pick_a_level"))
        tiers = ["HIGH"]
    if not runs.empty:
        last = runs.iloc[-1]
        scored, skipped = int(last["windows_scored"]), int(last["windows_skipped"])
        coverage = scored / (scored + skipped) if scored + skipped else 0
        scanned = str(last["regions"]).split(";")
        st.markdown("---")
        st.markdown(f'<div class="scan">{t("last_update")}<br><b>{fmt(last["date"])}</b></div>',
                    unsafe_allow_html=True)
        st.caption(f'{t("area_scanned")}: ' + (t("all_ghana") if len(scanned) >= GAUL_REGION_COUNT
                                                 else ", ".join(scanned)))
        st.metric(t("scan_coverage"), f"{coverage:.0%}", help=t("scan_coverage_help"))

st.markdown(f'<div class="brand"><h1>{t("title")}</h1></div>'
            f'<div class="sub">{t("subtitle")}</div>', unsafe_allow_html=True)

def by_tier(frame):
    """Keep the alert levels chosen in the sidebar (a site's level is its highest confidence)."""
    return frame if frame.empty else frame[frame["alert_level"].isin(tiers)]


df = by_tier(filter_region(df_all, region))
if df_all.empty:
    st.info(t("no_data"))
    footer(t)
    st.stop()

latest = df_all["date"].max()
month_start = latest - dt.timedelta(days=30)
scan_dates = sorted(df_all["date"].unique())
n_scans = len(runs) if not runs.empty else len(scan_dates)
scans_30 = sum(d > month_start for d in scan_dates)

tab_live, tab_30, tab_sites, tab_prot, tab_hist = st.tabs(
    [t("tab_live"), t("tab_30"), t("tab_sites"), t("tab_protected"), t("tab_history")])

# Latest scan ─────────────────────────────────────────────────────────────────
with tab_live:
    period(t("period_latest", date=fmt(latest)))
    week = by_tier(site_table(version, region, latest, latest))
    empty = week.empty
    kpis([
        (t("sites_this_week"), f"{len(week):,}", "", t("sites_this_week_help")),
        (t("new_this_week"), f"{0 if empty else (week['first_seen'] == latest).sum():,}", "",
         t("new_this_week_help")),
        (t("high_alerts"), f"{0 if empty else (week['alert_level'] == 'HIGH').sum():,}", "> 0.80",
         t("high_alerts_help")),
        (t("districts_affected"), f"{0 if empty else week['district'].nunique():,}", "", ""),
        (t("in_reserves"), f"{0 if empty else int(week['in_forest_reserve'].sum()):,}", "",
         t("in_reserves_help")),
    ])
    st.write("")
    c1, c2, c3, c4 = st.columns([1.3, 1, 1, 1.6])
    basemap = c1.radio(t("basemap"), ["satellite", "dark"], format_func=t, horizontal=True, key="bm_live")
    show_d = c2.checkbox(t("show_districts"), value=True)
    show_r = c3.checkbox(t("show_rivers"), value=False)
    show_res = c4.checkbox(t("show_reserves"), value=True)
    if show_r and overlay("rivers") is None:
        st.caption(t("rivers_unavailable"))
    legend([f'<span><span class="dot" style="background:#4ade80;opacity:.7"></span>{t("forest_reserve")}</span>']
           if show_res else [])
    lines = [(overlay("regions"), "rgba(255,255,255,0.55)", 1.2)]
    if show_d:
        lines.append((overlay("districts"), "rgba(255,255,255,0.22)", 0.6))
    if show_r:
        lines.append((overlay("rivers"), "rgba(56,189,248,0.75)", 1.0))
    if empty:
        st.info(t("no_rows"))
    else:
        center, zoom = view_for(week["lat"].values, week["lon"].values)
        fig = site_traces(go.Figure(), week, t, show_res, latest)
        st.plotly_chart(style_map(fig, center, zoom, basemap, lines), width="stretch", config=MAP_CONFIG)
        sites_table(week, t, n_scans)

# Last 30 days ────────────────────────────────────────────────────────────────
with tab_30:
    period(t("period_30", date=fmt(latest), n=scans_30))
    d30 = df[df["date"] > month_start]
    s30 = by_tier(site_table(version, region, month_start + dt.timedelta(days=1), latest))
    new = 0 if s30.empty else (s30["first_seen"] > month_start).sum()
    kpis([
        (t("detections"), f"{len(d30):,}", "", t("detections_help")),
        (t("high_alerts"), f"{0 if s30.empty else (s30['alert_level'] == 'HIGH').sum():,}", "> 0.80",
         t("high_alerts_help")),
        (t("districts_affected"), f"{d30['district'].nunique():,}", "", ""),
        (t("new_sites"), f"{new:,}", "", t("new_sites_help")),
        (t("recurring_sites"), f"{len(s30) - new:,}", "", t("recurring_sites_help")),
    ])
    st.write("")
    left, right = st.columns([1.55, 1])
    with left:
        heading(t("hotspots"), t("hotspots_help"))
        if d30.empty:
            st.info(t("no_rows"))
        else:
            cells, squares = D.hotspot_grid(d30)
            fig = go.Figure(go.Choroplethmap(
                geojson=squares, locations=cells["cell"], z=cells["n"], zmin=0,
                zmax=max(cells["n"].quantile(0.99), 1),
                colorscale=[[0, "rgba(45,212,191,0.10)"], [0.35, "rgba(45,212,191,0.65)"],
                            [0.65, "rgba(255,166,43,0.85)"], [1, "rgba(255,77,94,0.95)"]],
                marker_line_width=0, showscale=False,
                hovertemplate=t("detections") + ": %{z}<extra></extra>"))
            center, zoom = view_for(d30["lat"].values, d30["lon"].values)
            st.plotly_chart(style_map(fig, center, zoom, "dark",
                                      [(overlay("regions"), "rgba(255,255,255,0.35)", 1)], 520),
                            width="stretch", config=MAP_CONFIG)
    with right:
        heading(t("top_districts"))
        if not s30.empty:
            top = s30.groupby("district").size().sort_values().tail(12)
            fig = go.Figure(go.Bar(x=top.values, y=top.index, orientation="h", marker_color=ACCENT,
                                   hovertemplate="%{y}: %{x}<extra></extra>"))
            fig = plot_layout(fig, 520)
            # Room for the longest name; automatic margins measure before the web font loads.
            fig.update_layout(margin_l=12 + 7 * max(len(name) for name in top.index))
            fig.update_yaxes(automargin=False)
            fig.update_xaxes(title_text=t("sites_axis"))
            st.plotly_chart(fig, width="stretch", config={"displaylogo": False})
    heading(t("weekly_trend"), t("weekly_trend_help"))
    if df.empty:
        st.info(t("no_rows"))
    else:
        trend = df.groupby(["date", "alert_level"]).size().unstack(fill_value=0).reindex(columns=D.TIERS, fill_value=0)
        fig = go.Figure([go.Bar(x=trend.index, y=trend[tier], name=tier, marker_color=D.TIER_COLOURS[tier],
                                hovertemplate=f"%{{x|%d %b %Y}} · {tier}: %{{y}}<extra></extra>")
                         for tier in reversed(D.TIERS) if tier in tiers])
        fig.update_layout(barmode="stack")
        fig = plot_layout(fig, 280, legend=True)
        fig.update_layout(legend=dict(traceorder="reversed"))
        st.plotly_chart(fig, width="stretch", config={"displaylogo": False})

# Priority sites ──────────────────────────────────────────────────────────────
with tab_sites:
    st.caption(t("sites_help"))
    c1, c3, c4 = st.columns([1.4, 1.2, 1.2])
    weeks_back = c1.slider(t("period_weeks_label"), 1, 26, 4, help=t("period_weeks_help"))
    river_km = c3.selectbox(t("max_river_km"), [None, 0.5, 1, 2, 5], help=t("max_river_km_help"),
                            format_func=lambda v: t("any") if v is None else f"{v:g} km")
    c4.write("")
    only_res = c4.checkbox(t("only_reserves"))
    period(t("period_weeks", n=weeks_back, date=fmt(latest)))
    sites = site_table(version, region, latest - dt.timedelta(weeks=weeks_back) + dt.timedelta(days=1), latest)
    if not sites.empty:
        sites = sites[sites["alert_level"].isin(tiers)]
        if only_res:
            sites = sites[sites["in_forest_reserve"]]
        if river_km is not None:
            sites = sites[sites["river_distance_m"] <= river_km * 1000]
    if sites.empty:
        st.info(t("no_rows"))
    else:
        sites_table(sites, t, n_scans)
        downloads(sites.drop(columns=["site_id"]), f"famm_priority_sites_{latest}", t, ("csv", "kml"))

# Forest reserves ─────────────────────────────────────────────────────────────
with tab_prot:
    st.caption(t("protected_help"))
    period(t("period_all", n=n_scans))
    res_sites = by_tier(site_table(version, region, df_all["date"].min(), latest))
    res_sites = res_sites[res_sites["in_forest_reserve"]] if not res_sites.empty else res_sites
    if res_sites.empty:
        st.info(t("no_reserve_hits"))
    else:
        res_det = df[df["in_forest_reserve"]]
        by_reserve = (res_det.groupby("reserve_name")
                      .agg(sites=("site_id", "nunique"), detections=("date", "size"),
                           max_confidence=("confidence", "max"), last_seen=("date", "max"))
                      .sort_values(["sites", "max_confidence"], ascending=False).reset_index())
        kpis([(t("in_reserves"), f"{len(res_sites):,}", "", t("in_reserves_help")),
              (t("reserves_affected"), f"{len(by_reserve):,}", "", ""),
              (t("high_alerts"), f"{(res_sites['alert_level'] == 'HIGH').sum():,}", "> 0.80",
               t("high_alerts_help"))])
        st.write("")
        left, right = st.columns([1, 1.3])
        with left:
            st.dataframe(by_reserve, hide_index=True, width="stretch", column_config={
                "reserve_name": t("reserve"), "sites": t("reserve_sites"),
                "detections": st.column_config.NumberColumn(t("detections"), help=t("detections_help")),
                "max_confidence": st.column_config.ProgressColumn(
                    t("max_confidence"), help=t("max_confidence_help"), min_value=0.3, max_value=1.0, format="%.2f"),
                "last_seen": st.column_config.DateColumn(t("last_seen"), help=t("last_seen_help"))})
        with right:
            center, zoom = view_for(res_sites["lat"].values, res_sites["lon"].values)
            fig = site_traces(go.Figure(), res_sites, t, False)
            st.plotly_chart(style_map(fig, center, zoom, "satellite",
                                      [(overlay("regions"), "rgba(255,255,255,0.5)", 1)], 460),
                            width="stretch", config=MAP_CONFIG)
        sites_table(res_sites, t, n_scans)

# History & download ──────────────────────────────────────────────────────────
with tab_hist:
    first, last_date = df_all["date"].min(), df_all["date"].max()
    c1, c2, _ = st.columns([1.4, 1.2, 1.2])
    picked = c1.date_input(t("date_range"), (first, last_date), min_value=first, max_value=last_date)
    start, end = picked if isinstance(picked, tuple) and len(picked) == 2 else (first, last_date)
    district_opts = filter_region(all_districts, region)
    district = c2.selectbox(t("district"), [None] + district_opts["name"].tolist(),
                            format_func=lambda d: t("all_districts") if d is None else d)
    hist = df[(df["date"] >= start) & (df["date"] <= end)]
    if district:
        hist = hist[hist["district"] == district]
    hist = hist.sort_values(["date", "confidence"], ascending=[False, False]).copy()
    hist["coordinates"] = [f"{la:.5f}, {lo:.5f}" for la, lo in zip(hist["lat"], hist["lon"])]
    hist["reserve_name"] = hist["reserve_name"].replace("", t("none"))
    hist["river_km"] = (hist["river_distance_m"] / 1000).round(1)
    st.caption(f"{len(hist):,} {t('detections').lower()}")
    st.dataframe(
        hist, hide_index=True, width="stretch", height=420,
        column_order=["date", "alert_level", "confidence", "coordinates", "district", "region",
                      "reserve_name", "river_km", "site_id"],
        column_config={
            "date": t("date"),
            "alert_level": st.column_config.TextColumn(t("alert_level"), help=t("alert_level_help")),
            "confidence": st.column_config.NumberColumn(t("confidence"), format="%.3f"),
            "coordinates": st.column_config.TextColumn(t("coordinates"), help=t("coordinates_help")),
            "district": t("district"), "region": t("region"),
            "reserve_name": st.column_config.TextColumn(t("forest_reserve"), help=t("forest_reserve_help")),
            "river_km": st.column_config.NumberColumn(t("river_km"), help=t("river_km_help"), format="%.1f"),
            "site_id": st.column_config.NumberColumn(t("site"), help=t("site_help"))})
    export_cols = ["date", "lat", "lon", "confidence", "alert_level", "region", "district",
                   "in_forest_reserve", "reserve_name", "river_distance_m", "site_id"]
    downloads(hist[export_cols], f"famm_detections_{start}_{end}", t)

footer(t)
