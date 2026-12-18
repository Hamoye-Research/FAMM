"""Loading detections, merging them into sites, and building downloads."""

import hashlib
import io
import json
import os
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import urlopen
from xml.sax.saxutils import escape

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
ASSETS = Path(__file__).resolve().parent / "assets"

# Detections are published by the pipeline in the public FAMM repo. A local
# folder (FAMM_DETECTIONS_DIR) is used instead when set, for previews.
DATA_URL = os.environ.get("FAMM_DATA_URL",
                          "https://raw.githubusercontent.com/Hamoye-Research/FAMM/main/data")
_local = os.environ.get("FAMM_DETECTIONS_DIR")
LOCAL_DIR = Path(_local).parent if _local else None


def _fetch(rel):
    """Bytes of a file under data/ (e.g. "detections/runs.csv"), or None if absent."""
    if LOCAL_DIR is not None:
        path = LOCAL_DIR / rel
        return path.read_bytes() if path.exists() else None
    try:
        with urlopen(f"{DATA_URL}/{rel}", timeout=60) as r:
            return r.read()
    except HTTPError as e:
        if e.code == 404:
            return None
        raise

TIERS = ["HIGH", "MEDIUM", "LOW"]
TIER_RANK = {t: i for i, t in enumerate(TIERS)}
TIER_COLOURS = {"HIGH": "#ff4d5e", "MEDIUM": "#ffa62b", "LOW": "#f5d547"}

# Windows sit on a 1.28 km grid (128 px stride at 10 m), so neighbouring
# windows are at most 1.81 km apart diagonally. Detections closer than this
# are treated as the same site.
LINK_M = 1900


def data_version():
    """Changes whenever the pipeline publishes (it appends to runs.csv), so caches refresh."""
    raw = _fetch("detections/runs.csv")
    return hashlib.md5(raw).hexdigest() if raw else ""


def load_detections():
    runs = load_runs()
    dates = sorted(set(runs["date"].astype(str))) if not runs.empty else []
    raws = [_fetch(f"detections/{d}.csv.gz") for d in dates]
    frames = [pd.read_csv(io.BytesIO(r), compression="gzip") for r in raws if r]
    frames = [f for f in frames if not f.empty]
    if not frames:
        return pd.DataFrame()
    df = pd.concat(frames, ignore_index=True)
    df["date"] = pd.to_datetime(df["date"]).dt.date
    df["in_forest_reserve"] = pd.to_numeric(df["in_forest_reserve"], errors="coerce").fillna(0).astype(bool)
    df["reserve_name"] = df["reserve_name"].fillna("")
    df["river_distance_m"] = pd.to_numeric(df["river_distance_m"], errors="coerce")
    return df


def load_runs():
    raw = _fetch("detections/runs.csv")
    if not raw:
        return pd.DataFrame()
    runs = pd.read_csv(io.BytesIO(raw))
    runs["date"] = pd.to_datetime(runs["date"]).dt.date
    return runs.sort_values("date")


def load_geojson(path):
    path = Path(path)
    return json.loads(path.read_text()) if path.exists() else None


def load_rivers():
    raw = _fetch("context/rivers.geojson")
    return json.loads(raw) if raw else None


# ── Hotspots ─────────────────────────────────────────────────────────────────
def hotspot_grid(df, size=0.1):
    """Detections per grid square (0.1 degrees, about 11 km), with the squares as GeoJSON."""
    cells = (pd.DataFrame({"x": np.floor(df["lon"] / size).astype(int),
                           "y": np.floor(df["lat"] / size).astype(int)})
             .groupby(["x", "y"]).size().reset_index(name="n"))
    cells["cell"] = cells["x"].astype(str) + "_" + cells["y"].astype(str)
    features = []
    for x, y, cell in zip(cells["x"].tolist(), cells["y"].tolist(), cells["cell"]):
        w, s, e, n = (round(v * size, 6) for v in (x, y, x + 1, y + 1))
        features.append({"type": "Feature", "id": cell, "properties": {},
                         "geometry": {"type": "Polygon",
                                      "coordinates": [[[w, s], [e, s], [e, n], [w, n], [w, s]]]}})
    return cells, {"type": "FeatureCollection", "features": features}


# ── Sites ────────────────────────────────────────────────────────────────────
def _cluster(lon, lat):
    """Single-linkage clustering of points within LINK_M, via a grid hash."""
    lat0 = np.deg2rad(np.mean(lat))
    x = np.asarray(lon) * 111320 * np.cos(lat0)
    y = np.asarray(lat) * 110540
    parent = list(range(len(x)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    cells = {}
    for i, key in enumerate(zip((x // LINK_M).astype(int), (y // LINK_M).astype(int))):
        cells.setdefault(key, []).append(i)
    for (cx, cy), members in cells.items():
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for j in cells.get((cx + dx, cy + dy), []):
                    for i in members:
                        if i < j and (x[i] - x[j]) ** 2 + (y[i] - y[j]) ** 2 <= LINK_M ** 2:
                            parent[find(i)] = find(j)
    roots = [find(i) for i in range(len(x))]
    _, labels = np.unique(roots, return_inverse=True)
    return labels


def assign_sites(df):
    """Add a site_id column: the same window position always gets the same site."""
    if df.empty:
        return df.assign(site_id=pd.Series(dtype=int))
    positions = df[["lon", "lat"]].drop_duplicates().reset_index(drop=True)
    positions["site_id"] = _cluster(positions["lon"].values, positions["lat"].values) + 1
    return df.merge(positions, on=["lon", "lat"], how="left")


def summarise_sites(df):
    """One row per site over the detections given."""
    if df.empty:
        return pd.DataFrame()
    g = df.groupby("site_id")
    sites = pd.DataFrame({
        "lat": g.apply(lambda s: np.average(s["lat"], weights=s["confidence"]), include_groups=False),
        "lon": g.apply(lambda s: np.average(s["lon"], weights=s["confidence"]), include_groups=False),
        "max_confidence": g["confidence"].max(),
        "detections": g.size(),
        "first_seen": g["date"].min(),
        "last_seen": g["date"].max(),
        "weeks_seen": g["date"].nunique(),
        "region": g["region"].agg(lambda s: s.mode().iat[0]),
        "district": g["district"].agg(lambda s: s.mode().iat[0]),
        "in_forest_reserve": g["in_forest_reserve"].any(),
        "reserve_name": g["reserve_name"].agg(lambda s: ", ".join(sorted({n for n in s if n}))),
        "river_distance_m": g["river_distance_m"].min(),
    }).reset_index()
    sites["alert_level"] = np.select(
        [sites["max_confidence"] > 0.8, sites["max_confidence"] > 0.5], ["HIGH", "MEDIUM"], "LOW")
    sites["maps_url"] = [
        f"https://www.google.com/maps/@{la:.5f},{lo:.5f},1500m/data=!3m1!1e3"
        for la, lo in zip(sites["lat"], sites["lon"])]
    sites["tier_rank"] = sites["alert_level"].map(TIER_RANK)
    return sites.sort_values(["tier_rank", "weeks_seen", "max_confidence"],
                             ascending=[True, False, False]).drop(columns="tier_rank")


# ── Downloads ────────────────────────────────────────────────────────────────
def to_csv(df):
    return df.to_csv(index=False).encode()


def to_geojson(df):
    out = df.copy()
    for c in out.columns:
        if out[c].dtype == object:
            out[c] = out[c].astype(str)
    features = [{"type": "Feature",
                 "geometry": {"type": "Point", "coordinates": [r.pop("lon"), r.pop("lat")]},
                 "properties": r}
                for r in json.loads(out.to_json(orient="records"))]
    return json.dumps({"type": "FeatureCollection", "features": features}).encode()


def to_kml(df, name="FAMM detections"):
    styles = "".join(
        f'<Style id="{t}"><IconStyle><color>ff{c[5:7]}{c[3:5]}{c[1:3]}</color>'
        f'<Icon><href>http://maps.google.com/mapfiles/kml/shapes/placemark_circle.png</href></Icon>'
        f'</IconStyle></Style>'
        for t, c in TIER_COLOURS.items())
    marks = []
    for r in df.itertuples(index=False):
        rows = "".join(f"<tr><td>{escape(str(c))}</td><td>{escape(str(getattr(r, c)))}</td></tr>"
                       for c in df.columns if c not in ("lon", "lat", "maps_url"))
        label = f"{getattr(r, 'alert_level', '')} {getattr(r, 'district', '')}".strip()
        marks.append(
            f"<Placemark><name>{escape(label)}</name>"
            f"<styleUrl>#{getattr(r, 'alert_level', 'LOW')}</styleUrl>"
            f"<description><![CDATA[<table>{rows}</table>]]></description>"
            f"<Point><coordinates>{r.lon},{r.lat},0</coordinates></Point></Placemark>")
    return ('<?xml version="1.0" encoding="UTF-8"?>'
            '<kml xmlns="http://www.opengis.net/kml/2.2"><Document>'
            f"<name>{escape(name)}</name>{styles}{''.join(marks)}</Document></kml>").encode()
