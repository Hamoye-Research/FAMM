"""Interface text in English and Twi.

Twi entries are the translations from the original FAMM dashboard. Keys
missing from TW fall back to English; they need translating by a Twi speaker
before the toggle is complete.
"""

EN = {
    "title": "Fast-Track ASM Monitor (FAMM)",
    "subtitle": "Weekly satellite detection of artisanal and small-scale mining in Ghana",
    "language": "Language",
    "region": "Region",
    "district": "District",
    "all_regions": "All regions",
    "south_west": "South-western Ghana",
    "region_note": ("FAMM was developed and tested in south-western Ghana. "
                    "Results for other regions are exploratory."),
    "all_districts": "All districts",
    "date": "Date",
    "date_range": "Date range",
    "alert_level": "Alert level",
    "alert_levels_shown": "Alert levels shown",
    "alert_levels_shown_help": ("Starts with HIGH alerts, the strongest leads. Add MEDIUM and LOW to see "
                                "more sites; most LOW alerts are expected to be false."),
    "pick_a_level": "Choose at least one alert level. Showing HIGH.",
    "alert_level_help":"From the model's confidence: HIGH above 0.80, MEDIUM above 0.50, LOW from 0.30.",
    "confidence": "Confidence",
    "coordinates": "Coordinates",
    "coordinates_help": "Latitude, longitude (WGS 84) of the site centre.",
    "last_update": "Last scan",
    "area_scanned": "Area scanned",
    "all_ghana": "All of Ghana",
    "download_csv": "Download CSV",
    "download_geojson": "Download GeoJSON",
    "download_kml": "Download KML",
    "kml_help": "KML opens in Google Earth and most field mapping apps on phones.",

    "tab_live": "Latest scan",
    "tab_30": "Last 30 days",
    "tab_sites": "Priority sites",
    "tab_protected": "Forest reserves",
    "tab_history": "History & download",

    "period_latest": "Weekly scan of {date}",
    "period_30": "30 days to {date} · {n} weekly scans",
    "period_weeks": "Past {n} weeks to {date}",
    "period_all": "Past 6 months · {n} weekly scans",

    "scan_coverage": "Clear-sky coverage",
    "scan_coverage_help": ("Share of the scanned area with enough cloud-free imagery to be checked this "
                           "week. Mining under persistent cloud cannot be seen."),
    "no_data": "No detections yet. The first weekly scan has not been published.",
    "no_rows": "Nothing matches the current filters.",

    "sites_this_week": "Sites flagged",
    "sites_this_week_help": "Mining sites the model flagged in the latest weekly scan.",
    "new_this_week": "New this week",
    "new_this_week_help": "Sites flagged for the first time in the past 6 months in the latest scan.",
    "detections": "Detections",
    "detections_help": "Individual 2.56 km squares flagged by the model. One site usually has several.",
    "high_alerts": "HIGH alerts",
    "high_alerts_help": "Sites where the model's confidence is above 0.80.",
    "districts_affected": "Districts affected",
    "new_sites": "New sites",
    "new_sites_help": "Sites first flagged during this period.",
    "recurring_sites": "Recurring sites",
    "recurring_sites_help": "Sites flagged during this period that had also been flagged before it.",
    "in_reserves": "In forest reserves",
    "in_reserves_help": "Sites inside gazetted forest reserves, where all mining is prohibited.",

    "basemap": "Basemap",
    "satellite": "Satellite",
    "dark": "Dark",
    "show_districts": "District boundaries",
    "show_rivers": "Rivers",
    "show_reserves": "Highlight sites in forest reserves",
    "rivers_unavailable": "River layer appears after the next weekly scan.",
    "map_new": "New this week",
    "not_in_reserve": "Not in a reserve",
    "none": "None",

    "hotspots": "Hotspots",
    "hotspots_help": ("Detections in each square of about 11 km. Red squares have the most. "
                      "Compared with the rest of the area shown."),
    "top_districts": "Districts with most sites",
    "sites_axis": "Sites",
    "weekly_trend": "Detections per weekly scan, past 6 months",
    "weekly_trend_help": "Each bar is one weekly scan. Colours show alert level: red HIGH, orange MEDIUM, yellow LOW.",

    "site": "Site",
    "site_help": "Site number. Detections with the same number belong to the same site.",
    "first_seen": "First flagged",
    "first_seen_help": ("Earliest weekly scan in the past 6 months that flagged this site. "
                        "Not necessarily when mining began."),
    "last_seen": "Most recent flag",
    "last_seen_help": ("Latest weekly scan that flagged this site. Mining scars usually persist, so a "
                       "site can drop out because cloud hid it that week or the model missed it, not "
                       "only because the land was restored."),
    "weeks_seen": "Weeks flagged",
    "weeks_seen_help": ("How many of the weekly scans in the past 6 months flagged this site ({n} scans "
                        "in total). A site flagged week after week is stronger evidence than a one-off."),
    "max_confidence": "Highest confidence",
    "max_confidence_help": "The model's highest confidence for this site, from 0.30 to 1.00.",
    "forest_reserve": "Forest reserve",
    "forest_reserve_help": "Name of the gazetted forest reserve the site falls in, if any.",
    "river_km": "Distance to river (km)",
    "river_km_help": ("Straight-line distance to the nearest river in the HydroSHEDS main river network. "
                      "Most mining in Ghana is alluvial, along rivers."),
    "open_map": "Map",
    "open_map_help": "Open the site in Google Maps satellite view.",
    "sites_help": ("The model scans Ghana in overlapping 2.56 km squares, so one mining area is usually "
                   "flagged by several neighbouring squares. These are grouped into a single site. Sites "
                   "with the strongest evidence come first: alert level, then weeks flagged, then confidence."),
    "period_weeks_label": "Period (weeks)",
    "period_weeks_help": ("How many recent weekly scans to include. For example, 4 lists every site "
                          "flagged in any of the last 4 scans."),
    "only_reserves": "Only sites in forest reserves",
    "max_river_km": "Distance to river",
    "max_river_km_help": "Only show sites within this distance of a river.",
    "any": "Any",

    "reserve": "Reserve",
    "reserve_sites": "Sites",
    "reserves_affected": "Reserves affected",
    "protected_help": "Gazetted forest reserves (World Database on Protected Areas), where all mining is prohibited.",
    "no_reserve_hits": "No detections inside forest reserves in this period.",

    "footer_limits": ("Detections are leads for field verification, not proof of mining. "
                      "Coverage depends on cloud-free imagery."),
    "footer_cadence": ("Detections are currently updated monthly, with plans to revert back to "
                       "weekly updates in the future."),
    "footer_sources": (
        "Imagery: Copernicus Sentinel-2 via Google Earth Engine. Boundaries: geoBoundaries. "
        "Forest reserves: UNEP-WCMC and IUCN, World Database on Protected Areas. "
        "Rivers: WWF HydroSHEDS. Basemaps: Esri, Maxar, Earthstar Geographics; "
        "© CARTO, © OpenStreetMap contributors."
    ),
    "cite_as": "Cite as",
}

TW = {
    "region": "Mantam",
    "district": "Mansini",
    "all_regions": "Mantam Nyinaa",
    "all_districts": "Mansini Nyinaa",
    "date": "Da",
    "date_range": "Nna Dodow",
    "alert_level": "Kɔkɔbɔ Gyinabea",
    "confidence": "Gyidie",
    "coordinates": "Beaeɛ Nkyerɛkyerɛ",
    "last_update": "Nsakraeɛ A Etwa Toɔ",
    "download_csv": "Download CSV",
    "download_geojson": "Download GeoJSON",
}

LANGUAGES = {"en": ("English", EN), "tw": ("Twi", TW)}

CITATION = ("R. C. Tosanwumi and R. A. Badekale, “FAMM: a lightweight multispectral deep learning "
            "framework for operational remote sensing,” Proc. SPIE 14224, Earth Observing Systems XXXI, "
            "142240Z (2026)")
DOI = "10.1117/12.3115332"


def translator(lang):
    table = LANGUAGES[lang][1]
    return lambda key, **kw: table.get(key, EN[key]).format(**kw) if kw else table.get(key, EN[key])
