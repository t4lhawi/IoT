import React, { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Chart,
  Filler,
  LineController,
  LineElement,
  PointElement,
  CategoryScale,
  LinearScale,
  Tooltip,
} from "chart.js";
import "./styles.css";

Chart.register(Filler, LineController, LineElement, PointElement, CategoryScale, LinearScale, Tooltip);

const urls = {
  dashboard: "/",
  history: "/historique/",
  export: "/export-csv/",
  readings: "/api/readings/",
  alerts: "/api/alerts/",
};

const LIMITS = { temperature: 8, humidity: 85 };

/* ---------- helpers ---------- */

async function fetchJson(url) {
  const response = await fetch(url, { headers: { Accept: "application/json" } });
  if (!response.ok) throw new Error(`Erreur serveur (${response.status})`);
  return response.json();
}

const formatTime = (ts) => new Date(ts).toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit", second: "2-digit" });
const formatDate = (ts) => new Date(ts).toLocaleDateString("fr-FR", { weekday: "long", day: "numeric", month: "long" });
const formatDateTime = (ts) => new Date(ts).toLocaleString("fr-FR", { dateStyle: "short", timeStyle: "medium" });

const operatorTier = (n) => (n >= 10 ? 3 : n >= 5 ? 2 : 1);
const tierColor = { 1: "blue", 2: "orange", 3: "red" };

function usePolling(url, key, interval) {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => {
    let active = true;
    const load = async () => {
      try {
        const json = await fetchJson(url);
        if (active) {
          setData(json[key]);
          setError("");
        }
      } catch (e) {
        if (active) setError(e.message);
      }
    };
    load();
    const timer = window.setInterval(load, interval);
    return () => {
      active = false;
      window.clearInterval(timer);
    };
  }, [url, key, interval]);
  return [data, error];
}

function useColorScheme() {
  const query = "(prefers-color-scheme: dark)";
  const [dark, setDark] = useState(() => window.matchMedia(query).matches);
  useEffect(() => {
    const mq = window.matchMedia(query);
    const onChange = (e) => setDark(e.matches);
    mq.addEventListener("change", onChange);
    return () => mq.removeEventListener("change", onChange);
  }, []);
  return dark;
}

/* ---------- icons ---------- */

const ICONS = {
  grid: "M3 3h7v7H3zM14 3h7v7h-7zM14 14h7v7h-7zM3 14h7v7H3z",
  clock: "M12 7v5l3 2M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0z",
  download: "M12 3v12m0 0l-4-4m4 4l4-4M4 17v2a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-2",
  bell: "M6 8a6 6 0 1 1 12 0c0 7 3 9 3 9H3s3-2 3-9M10.3 21a1.9 1.9 0 0 0 3.4 0",
  inbox: "M22 12h-6l-2 3h-4l-2-3H2M5.5 5h13l3.5 7v6a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2v-6z",
  wifi: "M5 12.5a10 10 0 0 1 14 0M8.5 16a5 5 0 0 1 7 0M12 20h.01M2 9a15 15 0 0 1 20 0",
  filter: "M3 5h18l-7 8v6l-4 2v-8z",
};

function Icon({ name, size = 16 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d={ICONS[name]} />
    </svg>
  );
}

/* ---------- layout ---------- */

function Header({ page, exportUrl }) {
  return (
    <header className="topbar">
      <div className="topbar-inner">
        <div className="brand">
          <span className="brand-mark" aria-hidden="true">
            <span />
          </span>
          <div>
            <div className="brand-title">Réfrigérateur</div>
            <div className="brand-sub">Capteur DHT11 sur ESP8266</div>
          </div>
        </div>

        <nav className="segmented" aria-label="Navigation">
          <a href={urls.dashboard} className={page === "dashboard" ? "is-active" : ""} aria-current={page === "dashboard" ? "page" : undefined}>
            <Icon name="grid" /> Tableau de bord
          </a>
          <a href={urls.history} className={page === "history" ? "is-active" : ""} aria-current={page === "history" ? "page" : undefined}>
            <Icon name="clock" /> Historique
          </a>
        </nav>

        <a href={exportUrl} className="btn btn-primary">
          <Icon name="download" /> Exporter en CSV
        </a>
      </div>
    </header>
  );
}

function Notice({ children }) {
  return (
    <div className="notice" role="alert">
      {children}
    </div>
  );
}

/* ---------- chart ---------- */

function SensorChart({ readings, field, color, unit, dark }) {
  const canvasRef = useRef(null);
  const chartRef = useRef(null);

  useEffect(() => {
    if (!canvasRef.current) return undefined;
    const tick = dark ? "#98989d" : "#86868b";
    const grid = dark ? "rgba(255,255,255,.08)" : "rgba(0,0,0,.06)";
    chartRef.current = new Chart(canvasRef.current, {
      type: "line",
      data: { labels: [], datasets: [{ data: [] }] },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: "index", intersect: false },
        plugins: {
          legend: { display: false },
          tooltip: {
            backgroundColor: dark ? "#2c2c2e" : "#1d1d1f",
            titleColor: "#ffffff",
            bodyColor: "#ffffff",
            padding: 10,
            cornerRadius: 10,
            displayColors: false,
            callbacks: { label: (ctx) => `${ctx.parsed.y} ${unit}` },
          },
        },
        scales: {
          x: { grid: { display: false }, border: { display: false }, ticks: { color: tick, maxRotation: 0, autoSkip: true, maxTicksLimit: 6 } },
          y: { grid: { color: grid }, border: { display: false }, ticks: { color: tick, callback: (v) => `${v}` } },
        },
      },
    });
    return () => chartRef.current?.destroy();
  }, [unit, dark]);

  useEffect(() => {
    const chart = chartRef.current;
    if (!chart) return;
    const ordered = [...readings].reverse();
    chart.data.labels = ordered.map((r) => new Date(r.timestamp).toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" }));
    chart.data.datasets[0] = {
      data: ordered.map((r) => r[field]),
      borderColor: color,
      borderWidth: 2.5,
      fill: true,
      backgroundColor: (context) => {
        const { ctx, chartArea } = context.chart;
        if (!chartArea) return "transparent";
        const g = ctx.createLinearGradient(0, chartArea.top, 0, chartArea.bottom);
        g.addColorStop(0, `${color}33`);
        g.addColorStop(1, `${color}00`);
        return g;
      },
      tension: 0.4,
      pointRadius: 0,
      pointHoverRadius: 5,
      pointHoverBackgroundColor: color,
      pointHoverBorderColor: dark ? "#1c1c1e" : "#ffffff",
      pointHoverBorderWidth: 2,
    };
    chart.update("none");
  }, [readings, field, color, dark]);

  return (
    <div className="chart-wrapper">
      <canvas ref={canvasRef} />
    </div>
  );
}

/* ---------- dashboard pieces ---------- */

function Hero({ latest }) {
  const tooWarm = latest.temperature > LIMITS.temperature;
  const tooHumid = latest.humidity > LIMITS.humidity;
  return (
    <section className="hero">
      <div className="hero-main">
        <p className="hero-label">Température actuelle</p>
        <div className={`hero-value ${tooWarm ? "is-warn" : ""}`}>
          {latest.temperature}
          <span className="hero-unit">°C</span>
        </div>
        <p className={`hero-status ${tooWarm ? "is-warn" : "is-ok"}`}>
          <span className="dot" />
          {tooWarm ? `Trop chaud : le seuil est de ${LIMITS.temperature} °C` : "Dans la plage normale"}
        </p>
      </div>

      <dl className="hero-side">
        <div>
          <dt>Humidité</dt>
          <dd className={tooHumid ? "is-warn" : ""}>{latest.humidity} %</dd>
          <span className={`tag ${tooHumid ? "tag-red" : "tag-green"}`}>{tooHumid ? `Au-dessus de ${LIMITS.humidity} %` : "Taux optimal"}</span>
        </div>
        <div>
          <dt>Dernière mesure</dt>
          <dd>{formatTime(latest.timestamp)}</dd>
          <span className="muted small">{formatDate(latest.timestamp)}</span>
        </div>
      </dl>
    </section>
  );
}

function ChartCard({ readings, dark }) {
  const [metric, setMetric] = useState("temperature");
  const config = {
    temperature: { title: "Température", color: "#ff453a", unit: "°C" },
    humidity: { title: "Humidité", color: "#0a84ff", unit: "%" },
  }[metric];

  return (
    <section className="card">
      <div className="card-head">
        <div>
          <h2>{config.title}</h2>
          <p className="muted small">Les {Math.min(readings.length, 20)} dernières mesures</p>
        </div>
        <div className="segmented segmented-sm" role="tablist" aria-label="Choisir la mesure">
          {["temperature", "humidity"].map((m) => (
            <button key={m} role="tab" aria-selected={metric === m} className={metric === m ? "is-active" : ""} onClick={() => setMetric(m)}>
              {m === "temperature" ? "Température" : "Humidité"}
            </button>
          ))}
        </div>
      </div>
      <SensorChart readings={readings} field={metric} color={config.color} unit={config.unit} dark={dark} />
    </section>
  );
}

function Escalation({ current }) {
  const steps = [
    { tier: 1, name: "Opérateur 1", range: "Alertes 1 à 4" },
    { tier: 2, name: "Opérateur 2", range: "Alertes 5 à 9" },
    { tier: 3, name: "Opérateur 3", range: "Alertes 10 et plus" },
  ];
  const active = current ? operatorTier(current) : 0;
  return (
    <ol className="escalation" aria-label="Niveaux d'escalade">
      {steps.map((s) => (
        <li key={s.tier} className={`${s.tier === active ? "is-current" : ""} ${s.tier < active ? "is-done" : ""} tier-${tierColor[s.tier]}`}>
          <span className="step-name">{s.name}</span>
          <span className="muted small">{s.range}</span>
        </li>
      ))}
    </ol>
  );
}

function AlertsCard({ alerts }) {
  const last = alerts[0];
  return (
    <section className="card card-flush">
      <div className="card-head padded">
        <div>
          <h2>Alertes</h2>
          <p className="muted small">
            {last ? `${last.numero_alerte} alerte${last.numero_alerte > 1 ? "s" : ""} au compteur, dernier opérateur notifié : ${last.operateur}` : "Aucune alerte pour le moment"}
          </p>
        </div>
        <span className={`counter ${last ? `counter-${tierColor[operatorTier(last.numero_alerte)]}` : ""}`}>
          <Icon name="bell" /> {last ? `#${last.numero_alerte}` : "0"}
        </span>
      </div>

      <div className="padded-x">
        <Escalation current={last?.numero_alerte} />
      </div>

      <div className="table-scroll">
        <table className="table">
          <thead>
            <tr>
              <th>Date et heure</th>
              <th>N°</th>
              <th>Opérateur</th>
              <th className="num">Température</th>
              <th className="num">Humidité</th>
              <th>Motif</th>
            </tr>
          </thead>
          <tbody>
            {alerts.length ? (
              alerts.map((a, i) => (
                <tr key={`${a.numero_alerte}-${a.date_heure}-${i}`}>
                  <td className="nowrap">{a.date_heure}</td>
                  <td className="strong">#{a.numero_alerte}</td>
                  <td>
                    <span className={`tag tag-${tierColor[operatorTier(a.numero_alerte)]}`}>{a.operateur}</span>
                  </td>
                  <td className="num">{a.temperature} °C</td>
                  <td className="num">{a.humidity} %</td>
                  <td className="muted">{a.message}</td>
                </tr>
              ))
            ) : (
              <tr>
                <td colSpan="6">
                  <div className="empty">
                    <Icon name="bell" size={22} />
                    <p>Tout va bien. Les alertes apparaîtront ici.</p>
                  </div>
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}

function Skeleton() {
  return (
    <div className="skeleton" aria-busy="true" aria-label="Chargement">
      <div className="sk sk-hero" />
      <div className="sk sk-chart" />
    </div>
  );
}

/* ---------- pages ---------- */

function Dashboard() {
  const dark = useColorScheme();
  const [readings, readingError] = usePolling(`${urls.readings}?page_size=20`, "readings", 10000);
  const [alerts, alertError] = usePolling(urls.alerts, "alertes", 5000);
  const latest = readings?.[0];

  return (
    <>
      <Header page="dashboard" exportUrl={urls.export} />
      <main className="page">
        {(readingError || alertError) && <Notice>{readingError || alertError}. Nouvelle tentative automatique.</Notice>}

        {readings === null && !readingError ? (
          <Skeleton />
        ) : latest ? (
          <>
            <Hero latest={latest} />
            <ChartCard readings={readings} dark={dark} />
          </>
        ) : (
          <section className="card empty empty-lg">
            <Icon name="wifi" size={28} />
            <h2>En attente du capteur</h2>
            <p className="muted">Le tableau de bord s&apos;affichera dès que l&apos;ESP8266 enverra une première mesure.</p>
          </section>
        )}

        <AlertsCard alerts={alerts || []} />
      </main>
    </>
  );
}

function History() {
  const initial = new URLSearchParams(window.location.search);
  const [start, setStart] = useState(initial.get("start") || "");
  const [end, setEnd] = useState(initial.get("end") || "");
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    params.set("page_size", "50");
    fetchJson(`${urls.readings}?${params.toString()}`)
      .then((data) => {
        setResult(data);
        setError("");
      })
      .catch((e) => setError(e.message));
  }, []);

  const buildParams = (page) => {
    const params = new URLSearchParams();
    if (start) params.set("start", start);
    if (end) params.set("end", end);
    if (page) params.set("page", page);
    return params.toString();
  };

  const submitFilters = (event) => {
    event.preventDefault();
    window.location.assign(`${urls.history}?${buildParams()}`);
  };

  return (
    <>
      <Header page="history" exportUrl={`${urls.export}?${buildParams()}`} />
      <main className="page">
        <div className="page-title">
          <h1>Historique</h1>
          <p className="muted">Toutes les mesures du capteur, de la plus récente à la plus ancienne.</p>
        </div>

        <form className="filters" onSubmit={submitFilters}>
          <label>
            <span>Du</span>
            <input type="date" value={start} onChange={(e) => setStart(e.target.value)} />
          </label>
          <label>
            <span>Au</span>
            <input type="date" value={end} onChange={(e) => setEnd(e.target.value)} />
          </label>
          <button type="submit" className="btn btn-primary">
            <Icon name="filter" /> Filtrer
          </button>
          <a href={urls.history} className="btn btn-ghost">
            Réinitialiser
          </a>
        </form>

        {error && <Notice>{error}</Notice>}

        <section className="card card-flush">
          <div className="table-scroll">
            <table className="table">
              <thead>
                <tr>
                  <th>Date et heure</th>
                  <th className="num">Température</th>
                  <th className="num">Humidité</th>
                </tr>
              </thead>
              <tbody>
                {result?.readings.length ? (
                  result.readings.map((r) => (
                    <tr key={r.timestamp}>
                      <td className="nowrap">{formatDateTime(r.timestamp)}</td>
                      <td className="num">
                        <span className={`tag ${r.temperature > LIMITS.temperature ? "tag-red" : "tag-red-soft"}`}>{r.temperature} °C</span>
                      </td>
                      <td className="num">
                        <span className={`tag ${r.humidity > LIMITS.humidity ? "tag-orange" : "tag-blue"}`}>{r.humidity} %</span>
                      </td>
                    </tr>
                  ))
                ) : (
                  <tr>
                    <td colSpan="3">
                      <div className="empty">
                        <Icon name="inbox" size={22} />
                        <p>{result ? "Aucune mesure sur cette période. Essayez des dates plus larges." : "Chargement…"}</p>
                      </div>
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </section>

        {result && result.num_pages > 1 && (
          <nav className="pager" aria-label="Pagination">
            {result.has_previous ? (
              <a className="btn btn-ghost" href={`${urls.history}?${buildParams(result.page - 1)}`}>
                ‹ Précédent
              </a>
            ) : (
              <span />
            )}
            <span className="muted small">
              Page {result.page} sur {result.num_pages}
            </span>
            {result.has_next ? (
              <a className="btn btn-ghost" href={`${urls.history}?${buildParams(result.page + 1)}`}>
                Suivant ›
              </a>
            ) : (
              <span />
            )}
          </nav>
        )}
      </main>
    </>
  );
}

const root = document.getElementById("root");
if (root) {
  createRoot(root).render(window.location.pathname.startsWith(urls.history) ? <History /> : <Dashboard />);
}