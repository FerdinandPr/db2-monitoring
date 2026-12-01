/*
 * Business Charts (volkovlabs-echarts-panel): db2diag-Eintraege als Bubbles.
 * X = Zeit, Y = Level, Groesse = Anzahl Eintraege im Zeitabschnitt, Farbe je Level.
 * Daten: Prometheus, Abfrage A = sum by (level) (... db2diag:entries:count1m ...).
 *
 * Quelle fuer das Panel "Bubbles je Level" in config/grafana/dashboards/db2-diag-bubbles.json
 * (wird mit scripts/build-bubbles-dashboard.py dort eingesetzt).
 */
const ORDER = ["info", "event", "warning", "error", "severe", "critical"];
const COLORS = {
  info: "#73BF69",
  event: "#5794F2",
  warning: "#FADE2A",
  error: "#FF9830",
  severe: "#F2495C",
  critical: "#8F1A2B",
  unknown: "#8E8E8E",
};
const theme = context.grafana.theme;
const textColor = theme.colors.text.secondary;

const points = {};
let max = 0;
context.panel.data.series.forEach((frame) => {
  const time = frame.fields.find((f) => f.type === "time");
  const value = frame.fields.find((f) => f.type === "number");
  if (!time || !value) {
    return;
  }
  const level = String((value.labels && value.labels.level) || "unknown").toLowerCase();
  const list = (points[level] = points[level] || []);
  for (let i = 0; i < time.values.length; i++) {
    const v = value.values[i];
    if (v === null || v === undefined || !(v > 0)) {
      continue;
    }
    const count = Math.round(v);
    list.push([time.values[i], level, count]);
    max = Math.max(max, count);
  }
});

// Level von unten (Info) nach oben (Critical), unbekannte Level dahinter
const levels = ORDER.filter((l) => points[l] && points[l].length)
  .concat(Object.keys(points).filter((l) => !ORDER.includes(l) && points[l].length));

// Flaeche proportional zur Anzahl: Durchmesser ~ Wurzel, 8..48 px
const size = (count) => 8 + 40 * Math.sqrt(count / (max || 1));

const fmt = (ms) =>
  new Date(ms).toLocaleString("de-DE", {
    day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit",
  });

const range = context.panel.data.timeRange;

return {
  backgroundColor: "transparent",
  animation: false,
  title: levels.length
    ? undefined
    : { text: "Keine Eintraege im Zeitraum", left: "center", top: "middle",
        textStyle: { color: textColor, fontSize: 14, fontWeight: "normal" } },
  tooltip: {
    trigger: "item",
    formatter: (p) => `${fmt(p.value[0])}<br/>${p.marker}<b>${p.value[1]}</b>: ${p.value[2]} Eintraege`,
  },
  legend: { top: 0, data: levels, textStyle: { color: textColor } },
  grid: { left: 70, right: 30, top: 36, bottom: 30 },
  xAxis: {
    type: "time",
    min: range ? range.from.valueOf() : undefined,
    max: range ? range.to.valueOf() : undefined,
    axisLabel: { color: textColor, hideOverlap: true },
    axisLine: { lineStyle: { color: theme.colors.border.medium } },
    splitLine: { show: false },
  },
  yAxis: {
    type: "category",
    data: levels,
    axisLabel: { color: textColor },
    axisLine: { lineStyle: { color: theme.colors.border.medium } },
    splitLine: { show: true, lineStyle: { color: theme.colors.border.weak } },
  },
  series: levels.map((level) => ({
    name: level,
    type: "scatter",
    data: points[level],
    symbolSize: (v) => size(v[2]),
    itemStyle: {
      color: COLORS[level] || COLORS.unknown,
      opacity: 0.75,
      borderColor: theme.colors.background.primary,
      borderWidth: 1,
    },
    emphasis: { focus: "series", itemStyle: { opacity: 1 } },
  })),
};
