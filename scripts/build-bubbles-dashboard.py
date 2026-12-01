#!/usr/bin/env python3
"""
Erzeugt config/grafana/dashboards/db2-diag-bubbles.json.

Der Chart-Code des Bubble-Panels steht lesbar in
config/grafana/panels/db2-diag-bubbles.echarts.js und wird hier ins Dashboard eingesetzt.
Nach einer Aenderung am JS-Code oder hier:  python3 scripts/build-bubbles-dashboard.py
"""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
CODE = (ROOT / "config/grafana/panels/db2-diag-bubbles.echarts.js").read_text(encoding="utf-8")
OUT = ROOT / "config/grafana/dashboards/db2-diag-bubbles.json"

PROM = {"type": "prometheus", "uid": "prometheus"}
SEL = 'host=~"$host", db2_instance=~"$instance"'
COLORS = [("info", "#73BF69"), ("event", "#5794F2"), ("warning", "#FADE2A"),
          ("error", "#FF9830"), ("severe", "#F2495C"), ("critical", "#8F1A2B")]


def var(name, label, query):
    return {
        "name": name, "label": label, "type": "query", "datasource": PROM,
        "query": {"query": query, "refId": name}, "definition": query,
        "refresh": 2, "includeAll": True, "multi": True, "allValue": ".*", "sort": 1,
        "current": {"selected": True, "text": ["All"], "value": ["$__all"]},
    }


dashboard = {
    "uid": "db2-diag-bubbles",
    "title": "Db2 diag.log Bubbles",
    "description": "db2diag-Eintraege je Level als Bubbles (Groesse = Anzahl). Daten aus Prometheus (Loki-Recording-Rules).",
    "tags": ["db2"],
    "timezone": "browser",
    "schemaVersion": 39,
    "version": 1,
    "editable": True,
    "refresh": "1m",
    "time": {"from": "now-24h", "to": "now"},
    "links": [
        {"title": "Db2 diag.log", "type": "link", "icon": "dashboard",
         "url": "/d/db2-diag/db2-diag-log?${__url_time_range}"},
        {"title": "Db2 Übersicht", "type": "link", "icon": "dashboard",
         "url": "/d/db2-overview/db2-ubersicht?${__url_time_range}"},
    ],
    "templating": {"list": [
        var("host", "Host", "label_values(db2diag:entries:count1m, host)"),
        var("instance", "Instanz", 'label_values(db2diag:entries:count1m{host=~"$host"}, db2_instance)'),
    ]},
    "panels": [
        {
            "id": 1,
            "type": "volkovlabs-echarts-panel",
            "title": "Bubbles je Level",
            "description": "X = Zeit, Y = Level, Groesse = Anzahl Eintraege im Zeitabschnitt (Flaeche proportional), "
                           "Farbe je Level. Mauszeiger auf eine Bubble zeigt Zeit und Anzahl. "
                           "Klick auf ein Level in der Legende blendet es aus.",
            "datasource": PROM,
            "gridPos": {"x": 0, "y": 0, "w": 24, "h": 14},
            "interval": "1m",
            "maxDataPoints": 60,
            "targets": [{
                "datasource": PROM, "refId": "A", "range": True, "instant": False,
                "expr": f"sum by (level) (sum_over_time(db2diag:entries:count1m{{{SEL}}}[$__interval]))",
                "legendFormat": "{{level}}",
            }],
            "options": {
                "renderer": "canvas",
                "map": "none",
                "editorMode": "code",
                "editor": {"format": "auto"},
                "getOption": CODE,
            },
        },
        {
            "id": 2,
            "type": "bargauge",
            "title": "Eintraege je Level im Zeitraum",
            "datasource": PROM,
            "gridPos": {"x": 0, "y": 14, "w": 24, "h": 6},
            "targets": [{
                "datasource": PROM, "refId": "A", "range": False, "instant": True,
                "expr": f"sum by (level) (sum_over_time(db2diag:entries:count1m{{{SEL}}}[$__range]))",
                "legendFormat": "{{level}}",
            }],
            "options": {
                "orientation": "vertical", "displayMode": "gradient", "showUnfilled": True,
                "valueMode": "color", "namePlacement": "auto", "sizing": "auto",
                "reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False},
            },
            "fieldConfig": {
                "defaults": {"unit": "short", "decimals": 0, "min": 0,
                             "color": {"mode": "fixed", "fixedColor": "#8E8E8E"}},
                "overrides": [
                    {"matcher": {"id": "byName", "options": name},
                     "properties": [{"id": "color", "value": {"mode": "fixed", "fixedColor": color}}]}
                    for name, color in COLORS
                ],
            },
        },
    ],
}

OUT.write_text(json.dumps(dashboard, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"geschrieben: {OUT.relative_to(ROOT)}")
