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

Chart.register(
  Filler,
  LineController,
  LineElement,
  PointElement,
  CategoryScale,
  LinearScale,
  Tooltip,
);

const urls = {
  dashboard: "/",
  history: "/historique/",
  export: "/export-csv/",
  readings: "/api/readings/",
  alerts: "/api/alerts/",
};

async function fetchJson(url) {
  const response = await fetch(url, {
    headers: { Accept: "application/json" },
  });
  if (!response.ok) {
    throw new Error(`Erreur serveur (${response.status})`);
  }
  return response.json();
}

function formatTimestamp(timestamp) {
  return new Date(timestamp).toLocaleString("fr-FR");
}

function Header({ historyPage = false, exportUrl, alertNumber = 0 }) {
  return (
    <nav className="topbar sticky-top py-3 mb-4">
      <div className="container d-flex flex-wrap justify-content-between align-items-center gap-3">
        <div className="d-flex flex-wrap align-items-center gap-2">
          <span className="brand-icon">
            <i className="bi bi-cpu" />
          </span>
          <div>
            <div className="fw-bold fs-5 lh-1">
              {historyPage ? "Historique des relevés" : "Station IoT · DHT11"}
            </div>
            <small className="text-muted">
              {historyPage
                ? "Journal complet du capteur DHT11"
                : "Surveillance Réfrigérateur ESP8266"}
            </small>
          </div>
          {!historyPage && (
            <>
              <span className="live-badge ms-2">
                <span className="live-dot" /> En direct
              </span>
              <span className={`alert-counter-pill mono ${alertNumber ? "has-alerts" : ""}`}>
                <i className="bi bi-bell-fill" /> Compteur : {alertNumber}
              </span>
            </>
          )}
        </div>
        <div className="d-flex gap-2">
          {historyPage ? (
            <a href={urls.dashboard} className="btn btn-outline-dark btn-pro">
              <i className="bi bi-grid-1x2 me-1" /> Dashboard
            </a>
          ) : (
            <a href={urls.history} className="btn btn-outline-dark btn-pro">
              <i className="bi bi-clock-history me-1" /> Historique
            </a>
          )}
          <a href={exportUrl} className="btn btn-success btn-pro">
            <i className="bi bi-file-earmark-spreadsheet me-1" /> Exporter CSV
          </a>
        </div>
      </div>
    </nav>
  );
}

function SensorChart({ readings, label, color, unit }) {
  const canvasRef = useRef(null);
  const chartRef = useRef(null);

  useEffect(() => {
    if (!canvasRef.current) return undefined;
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
            backgroundColor: "#0f172a",
            padding: 10,
            cornerRadius: 8,
            displayColors: false,
            callbacks: { label: (context) => `${context.parsed.y} ${unit}` },
          },
        },
        scales: {
          x: {
            grid: { display: false },
            ticks: { color: "#64748b", maxRotation: 0, autoSkip: true, maxTicksLimit: 6 },
          },
          y: { grid: { color: "#f1f5f9" }, ticks: { color: "#64748b" } },
        },
      },
    });
    return () => chartRef.current?.destroy();
  }, [unit]);

  useEffect(() => {
    if (!chartRef.current) return;
    const chronological = [...readings].reverse();
    chartRef.current.data.labels = chronological.map((reading) =>
      new Date(reading.timestamp).toLocaleTimeString("fr-FR"),
    );
    chartRef.current.data.datasets[0] = {
      data: chronological.map((reading) => reading[label]),
      borderColor: color,
      borderWidth: 2.5,
      backgroundColor: `${color}20`,
      fill: true,
      tension: 0.35,
      pointRadius: 2,
      pointHoverRadius: 5,
      pointBackgroundColor: color,
    };
    chartRef.current.update("none");
  }, [readings, label, color]);

  return <div className="chart-wrapper"><canvas ref={canvasRef} /></div>;
}

function StatusPill({ high, normalText, highText }) {
  return (
    <span className={`status-pill ${high ? "status-high" : "status-normal"}`}>
      {high ? highText : normalText}
    </span>
  );
}

function Dashboard() {
  const [readings, setReadings] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [readingError, setReadingError] = useState("");
  const [alertError, setAlertError] = useState("");

  useEffect(() => {
    let active = true;
    const loadReadings = async () => {
      try {
        const data = await fetchJson(`${urls.readings}?page_size=20`);
        if (active) {
          setReadings(data.readings);
          setReadingError("");
        }
      } catch (error) {
        if (active) setReadingError(error.message);
      }
    };
    loadReadings();
    const timer = window.setInterval(loadReadings, 10000);
    return () => {
      active = false;
      window.clearInterval(timer);
    };
  }, []);

  useEffect(() => {
    let active = true;
    const loadAlerts = async () => {
      try {
        const data = await fetchJson(urls.alerts);
        if (active) {
          setAlerts(data.alertes);
          setAlertError("");
        }
      } catch (error) {
        if (active) setAlertError(error.message);
      }
    };
    loadAlerts();
    const timer = window.setInterval(loadAlerts, 5000);
    return () => {
      active = false;
      window.clearInterval(timer);
    };
  }, []);

  const latest = readings[0];
  const lastAlert = alerts[0];
  const counterClass = !lastAlert
    ? "bg-secondary"
    : lastAlert.numero_alerte >= 10
      ? "bg-danger"
      : lastAlert.numero_alerte >= 5
        ? "bg-warning text-dark"
        : "bg-primary";

  return (
    <>
      <Header exportUrl={urls.export} alertNumber={lastAlert?.numero_alerte || 0} />
      <main className="container pb-5">
        {(readingError || alertError) && (
          <div className="alert alert-warning" role="alert">
            {readingError || alertError}
          </div>
        )}
        {latest ? (
          <>
            <section className="row g-4 mb-4">
              <div className="col-md-4">
                <div className="pro-card p-4 h-100">
                  <div className="kpi-label">Température frigo</div>
                  <div className="kpi-value mono temperature">
                    {latest.temperature}<span className="fs-5 fw-normal text-muted"> °C</span>
                  </div>
                  <StatusPill
                    high={latest.temperature > 8}
                    normalText="Température normale"
                    highText="Température élevée (> 8 °C)"
                  />
                </div>
              </div>
              <div className="col-md-4">
                <div className="pro-card p-4 h-100">
                  <div className="kpi-label">Humidité relative</div>
                  <div className="kpi-value mono humidity">
                    {latest.humidity}<span className="fs-5 fw-normal text-muted"> %</span>
                  </div>
                  <StatusPill
                    high={latest.humidity > 85}
                    normalText="Taux optimal"
                    highText="Humidité élevée (> 85 %)"
                  />
                </div>
              </div>
              <div className="col-md-4">
                <div className="pro-card p-4 h-100">
                  <div className="kpi-label">Dernière synchronisation</div>
                  <div className="fs-4 fw-bold mono mt-2 mb-1">
                    {new Date(latest.timestamp).toLocaleTimeString("fr-FR")}
                  </div>
                  <div className="text-muted small fw-medium">
                    <i className="bi bi-calendar3 me-1" />
                    {new Date(latest.timestamp).toLocaleDateString("fr-FR")}
                  </div>
                </div>
              </div>
            </section>
            <section className="row g-4 mb-4">
              <div className="col-lg-6">
                <div className="pro-card p-4">
                  <h6 className="fw-bold">Évolution de la Température</h6>
                  <small className="text-muted">20 dernières mesures relevées (°C)</small>
                  <SensorChart readings={readings} label="temperature" color="#e11d48" unit="°C" />
                </div>
              </div>
              <div className="col-lg-6">
                <div className="pro-card p-4">
                  <h6 className="fw-bold">Évolution de l&apos;Humidité</h6>
                  <small className="text-muted">20 dernières mesures relevées (%)</small>
                  <SensorChart readings={readings} label="humidity" color="#0284c7" unit="%" />
                </div>
              </div>
            </section>
          </>
        ) : (
          <div className="pro-card p-5 text-center mb-4">
            <i className="bi bi-wifi fs-1 text-muted mb-3 d-block" />
            <h5 className="fw-bold">En attente des données du capteur</h5>
            <p className="text-muted mb-0">
              Dès que votre ESP8266 enverra une mesure, le tableau de bord s&apos;affichera automatiquement.
            </p>
          </div>
        )}

        <section className="pro-card overflow-hidden">
          <div className="p-4 border-bottom d-flex flex-wrap justify-content-between align-items-center gap-2">
            <div>
              <h6 className="fw-bold mb-0">
                <i className="bi bi-exclamation-triangle-fill text-danger me-2" />
                Historique des Alertes &amp; Escalade Opérateurs
              </h6>
              <small className="text-muted">
                1 à 4 : Opérateur 1 · 5 à 9 : Opérateur 2 · 10+ : Opérateur 3
              </small>
            </div>
            <span className={`badge rounded-pill fs-6 px-3 py-2 mono ${counterClass}`}>
              Compteur : {lastAlert ? `#${lastAlert.numero_alerte} (${lastAlert.operateur})` : "0"}
            </span>
          </div>
          <div className="table-responsive">
            <table className="table table-hover align-middle text-center mb-0">
              <thead className="table-light">
                <tr>
                  <th>Date &amp; Heure</th><th>N° Alerte</th><th>Opérateur notifié</th>
                  <th>Température</th><th>Humidité</th><th>Motif</th>
                </tr>
              </thead>
              <tbody>
                {alerts.length ? alerts.map((alert) => (
                  <tr key={`${alert.numero_alerte}-${alert.date_heure}`}>
                    <td className="mono small">{alert.date_heure}</td>
                    <td className="mono fw-bold">#{alert.numero_alerte}</td>
                    <td><span className={`badge ${alert.numero_alerte >= 10 ? "bg-danger" : alert.numero_alerte >= 5 ? "bg-warning text-dark" : "bg-primary"}`}>{alert.operateur}</span></td>
                    <td className="mono">{alert.temperature} °C</td>
                    <td className="mono">{alert.humidity} %</td>
                    <td>{alert.message}</td>
                  </tr>
                )) : (
                  <tr><td colSpan="6" className="text-muted py-4">Aucune alerte enregistrée pour le moment.</td></tr>
                )}
              </tbody>
            </table>
          </div>
        </section>
      </main>
    </>
  );
}

function History() {
  const currentParams = new URLSearchParams(window.location.search);
  const [start, setStart] = useState(currentParams.get("start") || "");
  const [end, setEnd] = useState(currentParams.get("end") || "");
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
      .catch((requestError) => setError(requestError.message));
  }, []);

  function makePageUrl(page) {
    const params = new URLSearchParams();
    if (start) params.set("start", start);
    if (end) params.set("end", end);
    params.set("page", page);
    return `${urls.history}?${params.toString()}`;
  }

  function submitFilters(event) {
    event.preventDefault();
    const params = new URLSearchParams();
    if (start) params.set("start", start);
    if (end) params.set("end", end);
    window.location.assign(`${urls.history}?${params.toString()}`);
  }

  const exportParams = new URLSearchParams();
  if (start) exportParams.set("start", start);
  if (end) exportParams.set("end", end);
  const exportUrl = `${urls.export}?${exportParams.toString()}`;

  return (
    <>
      <Header historyPage exportUrl={exportUrl} />
      <main className="container pb-5">
        <form className="pro-card p-3 mb-4 row g-3 align-items-end" onSubmit={submitFilters}>
          <div className="col-sm-4 col-md-3">
            <label htmlFor="start-date" className="form-label small fw-semibold text-muted mb-1">Date de début</label>
            <input id="start-date" type="date" value={start} onChange={(event) => setStart(event.target.value)} className="form-control" />
          </div>
          <div className="col-sm-4 col-md-3">
            <label htmlFor="end-date" className="form-label small fw-semibold text-muted mb-1">Date de fin</label>
            <input id="end-date" type="date" value={end} onChange={(event) => setEnd(event.target.value)} className="form-control" />
          </div>
          <div className="col-sm-4 col-md-6 d-flex gap-2">
            <button type="submit" className="btn btn-dark btn-pro">
              <i className="bi bi-funnel me-1" /> Filtrer
            </button>
            <a href={urls.history} className="btn btn-outline-secondary btn-pro">Réinitialiser</a>
          </div>
        </form>

        {error && <div className="alert alert-warning" role="alert">{error}</div>}
        <section className="pro-card overflow-hidden">
          <div className="table-responsive">
            <table className="table table-hover text-center mb-0">
              <thead>
                <tr><th className="text-start ps-4">Date &amp; Heure</th><th>Température</th><th>Humidité</th></tr>
              </thead>
              <tbody>
                {result?.readings.length ? result.readings.map((reading) => (
                  <tr key={reading.timestamp}>
                    <td className="text-start ps-4 mono text-secondary">
                      <i className="bi bi-clock me-2 text-muted" />{formatTimestamp(reading.timestamp)}
                    </td>
                    <td><span className="badge-temp mono">{reading.temperature} °C</span></td>
                    <td><span className="badge-hum mono">{reading.humidity} %</span></td>
                  </tr>
                )) : (
                  <tr><td colSpan="3" className="py-5 text-muted">
                    <i className="bi bi-inbox fs-3 d-block mb-2" />
                    {result ? "Aucune mesure trouvée pour cette période." : "Chargement…"}
                  </td></tr>
                )}
              </tbody>
            </table>
          </div>
        </section>

        {result && result.num_pages > 1 && (
          <nav className="mt-4">
            <ul className="pagination justify-content-center">
              {result.has_previous && <li className="page-item"><a className="page-link" href={makePageUrl(result.page - 1)}>‹ Précédent</a></li>}
              <li className="page-item disabled"><span className="page-link fw-semibold text-dark">Page {result.page} sur {result.num_pages}</span></li>
              {result.has_next && <li className="page-item"><a className="page-link" href={makePageUrl(result.page + 1)}>Suivant ›</a></li>}
            </ul>
          </nav>
        )}
      </main>
    </>
  );
}

const root = document.getElementById("root");
if (root) {
  createRoot(root).render(
    window.location.pathname.startsWith(urls.history) ? <History /> : <Dashboard />,
  );
}
