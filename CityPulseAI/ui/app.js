(function () {
  const payload = window.CITY_PULSE_DATA;
  if (!payload) return;

  const series = payload.timeline_336h || payload.timeline_168h || [];
  const fm = payload.metrics.forecasting_metrics || {};
  const am = payload.metrics.anomaly_detection_metrics || {};

  let lang = "en";
  let selectedIdx = Math.min(11, Math.max(0, series.length - 1));
  let chartInstance = null;

  // Hourly profile derived from model predictions so the What-If simulator tracks the trained hourly curve
  const hourlyBaseline = Array.from({ length: 24 }, (_, h) => {
    const matches = series.filter(r => {
      const dt = new Date(r.date_time.replace(" ", "T"));
      return !isNaN(dt.getTime()) && dt.getHours() === h;
    });
    if (matches.length) {
      const avg = matches.reduce((acc, item) => acc + Number(item.predicted_traffic || 0), 0) / matches.length;
      return Math.round(avg);
    }
    if (h >= 7 && h <= 9) return 4600;
    if (h >= 16 && h <= 18) return 5100;
    if (h >= 0 && h <= 4) return 650;
    return 2600;
  });

  const i18n = {
    en: {
      dir: "ltr",
      langBtn: "🌐 English",
      badge: "LIVE",
      title: "🚦 City Pulse AI — Smart Urban Radar & Commute Shield",
      sub: "Forecasting traffic and flagging unusual observed values; commute impacts are illustrative estimates.",
      lblMae: "Forecast Error (MAE)",
      subMae: "mean error on held-out test hours",
      lblAuc: "Anomaly Score (ROC-AUC)",
      subAuc: "not scored; this file has no incident labels",
      lblDelay: "Est. Commute Impact",
      subDelay: "delay & extra fuel in selected hour",
      lblCi: "Confidence Interval",
      subCi: "5th–95th quantile band",
      sec1Title: "1. Interactive Urban Pulse Timeline",
      sec1Desc: "Slide across hours or jump to a flagged observation; possible causes are illustrative.",
      prevBtn: "⬅️ Prev",
      nextBtn: "Next ➡️",
      anomBtn: "🚨 Jump to Anomaly Alert",
      selHour: "Selected Hour:",
      out1: "🔮 Predicted Value",
      out2: "📈 Predicted Trend",
      out3: "🎯 90% Prediction Interval",
      out4: "🚦 Normal / Unusual Status",
      out5: "✅ Actual vs. Predicted",
      sec2Title: "2. Judge Stress-Test Mode & Live \"What-If\" Simulator",
      sec2Desc: "Test judge scenarios with 1 click or drag sliders to see how City Pulse AI reacts!",
      sc1: "❄️ Rush Hour + Snow",
      sc2: "🎉 Midnight + Sudden Surge",
      sc3: "🚧 Evening Peak + Sudden Drop",
      simHour: "🕒 Hour of Day:",
      simWeather: "🌦️ Weather Condition:",
      simObs: "🚗 Observed Traffic:",
      simOutTitle: "🤖 Smart City Decision & Citizen Advice",
      lblExp: "Expected Traffic:",
      lblBand: "90% Confidence Band:",
      lblTrd: "Predicted Trend:",
      lblSt: "City Alert Status:",
      lblRc: "Illustrative possible cause:",
      lblImp: "Commute & Fuel Impact:",
      normal: "Normal",
      unusual: "Unusual",
      up: "Rising ↑",
      down: "Falling ↓",
      flat: "Steady →",
      footer: "City Pulse AI • LIVE"
    }
  };

  function calcImpact(actual, expected) {
    const ratio = Math.max(0, (actual - Math.max(200, expected)) / Math.max(400, expected));
    const delayMin = Math.round(Math.min(45, ratio * 28));
    const extraFuelPct = Math.round(Math.min(40, ratio * 24));
    return { delayMin, extraFuelPct };
  }

  function inferCause(row, isUnusual) {
    const w = (row.weather_main || "").toLowerCase();
    const diff = Number(row.actual_traffic) - Number(row.predicted_traffic);
    if (!isUnusual) {
      if (w.includes("snow")) return "Snow within normal pattern";
      if (w.includes("rain")) return "Rain within normal pattern";
      return "Normal urban traffic flow";
    }
    if (w.includes("snow")) return "Snowstorm & slick roads";
    if (w.includes("rain")) return "Heavy rain & slowdown";
    if (diff > 0) return "Special event or sudden volume surge";
    return "Sudden drop (possible incident or closure)";
  }

  function fmt(value, digits) { return Number.isFinite(Number(value)) ? Number(value).toFixed(digits) : "--"; }

  function applyStaticTexts() {
    const t = i18n[lang];
    document.documentElement.lang = lang;
    document.documentElement.dir = t.dir;

    document.getElementById("btn-lang").textContent = t.langBtn;
    document.getElementById("badge-text").textContent = t.badge;
    document.getElementById("hero-title").textContent = t.title;
    document.getElementById("hero-sub").textContent = t.sub;

    document.getElementById("lbl-mae").textContent = t.lblMae;
    document.getElementById("sub-mae").textContent = t.subMae;
    document.getElementById("lbl-auc").textContent = t.lblAuc;
    document.getElementById("sub-auc").textContent = t.subAuc;
    document.getElementById("lbl-delay").textContent = t.lblDelay;
    document.getElementById("sub-delay").textContent = t.subDelay;
    document.getElementById("lbl-ci").textContent = t.lblCi;
    document.getElementById("sub-ci").textContent = t.subCi;

    document.getElementById("kpi-mae").textContent = fmt(fm.MAE, 2);
    document.getElementById("kpi-rmse").textContent = fmt(fm.RMSE, 2);
    document.getElementById("kpi-r2").textContent = fmt(fm.R2, 4);
    document.getElementById("kpi-precision").textContent = fmt(am.Precision, 3);
    document.getElementById("kpi-recall").textContent = fmt(am.Recall, 3);
    document.getElementById("kpi-f1").textContent = fmt(am.F1_Score, 3);
    const auc = am.ROC_AUC;
    document.getElementById("kpi-auc").textContent = (auc === null || auc === undefined || auc === "") ? "—" : fmt(auc, 3);

    document.getElementById("sec1-title").textContent = t.sec1Title;
    document.getElementById("sec1-desc").textContent = t.sec1Desc;
    document.getElementById("btn-prev").textContent = t.prevBtn;
    document.getElementById("btn-next").textContent = t.nextBtn;
    document.getElementById("btn-anomaly").textContent = t.anomBtn;
    document.getElementById("lbl-sel-hour").textContent = t.selHour;
    document.getElementById("out1-title").textContent = t.out1;
    document.getElementById("out2-title").textContent = t.out2;
    document.getElementById("out3-title").textContent = t.out3;
    document.getElementById("out4-title").textContent = t.out4;
    document.getElementById("out5-title").textContent = t.out5;

    document.getElementById("sec2-title").textContent = t.sec2Title;
    document.getElementById("sec2-desc").textContent = t.sec2Desc;
    document.getElementById("btn-sc1").textContent = t.sc1;
    document.getElementById("btn-sc2").textContent = t.sc2;
    document.getElementById("btn-sc3").textContent = t.sc3;
    document.getElementById("lbl-sim-hour").textContent = t.simHour;
    document.getElementById("lbl-sim-weather").textContent = t.simWeather;
    document.getElementById("lbl-sim-obs").textContent = t.simObs;
    document.getElementById("sim-out-title").textContent = t.simOutTitle;
    document.getElementById("lbl-exp").textContent = t.lblExp;
    document.getElementById("lbl-band").textContent = t.lblBand;
    document.getElementById("lbl-trd").textContent = t.lblTrd;
    document.getElementById("lbl-st").textContent = t.lblSt;
    document.getElementById("lbl-rc").textContent = t.lblRc;
    document.getElementById("lbl-imp").textContent = t.lblImp;
    document.getElementById("footer-text").textContent = t.footer;
    document.getElementById("chart-hint").textContent = "Click the chart to select an hour.";
  }

  function updateInspector() {
    if (!series.length) return;
    const t = i18n[lang];
    const row = series[selectedIdx] || series[0];
    const prevRow = selectedIdx > 0 ? series[selectedIdx - 1] : row;
    const deltaPred = Number(row.predicted_traffic) - Number(prevRow.predicted_traffic);

    let trendStr = t.flat;
    if (deltaPred > 80) trendStr = `${t.up} (${deltaPred > 0 ? "+" : ""}${Math.round(deltaPred)})`;
    else if (deltaPred < -80) trendStr = `${t.down} (${Math.round(deltaPred)})`;

    const isUnus = row.status === "Unusual" || Number(row.true_anomaly) === 1;
    const cause = inferCause(row, isUnus);
    const { delayMin, extraFuelPct } = calcImpact(Number(row.actual_traffic), Number(row.predicted_traffic));

    document.getElementById("hour-slider").max = String(Math.max(0, series.length - 1));
    document.getElementById("hour-slider").value = String(selectedIdx);
    document.getElementById("slider-time-label").textContent = row.date_time;

    document.getElementById("kpi-delay").textContent = `+${delayMin}m / +${extraFuelPct}%`;

    document.getElementById("insp-pred").textContent = `${Math.round(Number(row.predicted_traffic)).toLocaleString()}`;
    document.getElementById("insp-weather").textContent =
      `Weather: ${row.weather_main} (${row.temp_c}°C)`;

    document.getElementById("insp-trend").textContent = trendStr;
    document.getElementById("insp-ci").textContent =
      `${Math.round(Number(row.ci_low_90)).toLocaleString()} – ${Math.round(Number(row.ci_high_90)).toLocaleString()}`;

    const statusCard = document.getElementById("insp-status-card");
    statusCard.classList.toggle("is-anomaly", isUnus);
    document.getElementById("insp-status").textContent = isUnus ? t.unusual : t.normal;
    document.getElementById("insp-cause").textContent = `Cause: ${cause}`;

    document.getElementById("insp-actual").textContent =
      `${Math.round(Number(row.actual_traffic)).toLocaleString()} / ${Math.round(Number(row.predicted_traffic)).toLocaleString()}`;
    document.getElementById("insp-impact").textContent =
      `Delay: +${delayMin} min • Fuel: +${extraFuelPct}%`;

    if (chartInstance) {
      chartInstance.data.datasets[3].pointRadius = series.map((row, index) => index === selectedIdx ? 6 : row.status === "Unusual" ? 5.5 : 1.5);
      chartInstance.data.datasets[3].pointBackgroundColor = series.map((row, index) => index === selectedIdx ? "#5b4cdb" : row.status === "Unusual" ? "#f87171" : "#ed9d66");
      chartInstance.update("none");
    }
  }

  function renderChart() {
    const canvas = document.getElementById("pulseChart");
    if (!canvas || typeof Chart === "undefined" || !series.length) return;

    const labels = series.map(r => r.date_time.slice(5, 16));
    const actualData = series.map(r => Number(r.actual_traffic));
    const predData = series.map(r => Number(r.predicted_traffic));
    const highData = series.map(r => Number(r.ci_high_90));
    const lowData = series.map(r => Number(r.ci_low_90));

    const pointColors = series.map((r, idx) => {
      if (idx === selectedIdx) return "#5b4cdb";
      if (r.status === "Unusual" || Number(r.true_anomaly) === 1) return "#f87171";
      return "rgba(251, 191, 36, 0.7)";
    });

    const pointRadii = series.map((r, idx) => {
      if (idx === selectedIdx) return 6;
      if (r.status === "Unusual" || Number(r.true_anomaly) === 1) return 5.5;
      return 1.5;
    });

    if (chartInstance) {
      chartInstance.destroy();
    }

    chartInstance = new Chart(canvas.getContext("2d"), {
      type: "line",
      data: {
        labels,
        datasets: [
          {
            label: "90% Upper",
            data: highData,
            borderColor: "rgba(91, 76, 219, 0.3)",
            borderWidth: 1,
            pointRadius: 0,
            fill: "+1",
            backgroundColor: "rgba(91, 76, 219, 0.12)"
          },
          {
            label: "90% Lower",
            data: lowData,
            borderColor: "rgba(91, 76, 219, 0.3)",
            borderWidth: 1,
            pointRadius: 0,
            fill: false
          },
          {
            label: "Predicted",
            data: predData,
            borderColor: "#6656e8",
            borderWidth: 2,
            pointRadius: 0,
            tension: 0.25
          },
          {
            label: "Actual",
            data: actualData,
            borderColor: "#e78959",
            borderWidth: 1.8,
            pointBackgroundColor: pointColors,
            pointRadius: pointRadii,
            tension: 0.2
          }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: "index", intersect: false },
        onClick: (event, elements) => {
          if (!elements.length) return;
          selectedIdx = elements[0].index;
          updateInspector();
        },
        plugins: {
          legend: {
            labels: { color: "#626581", font: { size: 12 } }
          }
        },
        scales: {
          x: {
            ticks: { color: "#797d99", maxTicksLimit: 10 },
            grid: { color: "rgba(148, 163, 184, 0.12)" }
          },
          y: {
            ticks: { color: "#797d99" },
            grid: { color: "rgba(148, 163, 184, 0.12)" }
          }
        }
      }
    });
  }

  function updateSimulator() {
    const t = i18n[lang];
    const h = Number(document.getElementById("sim-hour").value);
    const weather = document.getElementById("sim-weather").value;
    const obs = Number(document.getElementById("sim-obs").value);

    document.getElementById("sim-hour-val").textContent = `${String(h).padStart(2, "0")}:00`;
    document.getElementById("sim-obs-val").textContent = obs.toLocaleString();

    const mult = weather === "snow" ? 0.82 : weather === "rain" ? 0.92 : 1.0;
    const expected = Math.round(hourlyBaseline[h] * mult);
    const spread = Math.max(250, Math.round(expected * 0.16));
    const low = Math.max(50, expected - spread);
    const high = expected + spread;

    const nextH = (h + 1) % 24;
    const nextExp = Math.round(hourlyBaseline[nextH] * mult);
    const diffNext = nextExp - expected;
    const trendLabel = diffNext > 120 ? t.up : diffNext < -120 ? t.down : t.flat;

    const zScore = Math.abs(obs - expected) / Math.max(220, spread * 0.65);
    const isUnusual = zScore >= 2.2 || obs > high * 1.15 || obs < low * 0.72;

    document.getElementById("sim-expected").textContent = `${expected.toLocaleString()} ${"cars/hr"}`;
    document.getElementById("sim-band").textContent = `${low.toLocaleString()} – ${high.toLocaleString()}`;
    document.getElementById("sim-trend").textContent = trendLabel;

    const stEl = document.getElementById("sim-status");
    stEl.textContent = isUnusual ? t.unusual : t.normal;
    stEl.className = isUnusual ? "badge-unusual" : "badge-normal";

    let cause = "Steady normal flow";
    let advice = "Traffic is within normal bounds; standard commute is fine.";

    if (isUnusual && obs > expected) {
      cause = weather === "snow"
        ? ("Vehicle buildup due to snow slowdown")
        : ("Sudden demand surge or congestion buildup");
      advice = lang === "fa"
        ? "Suggestion: Delay departure 30-45 min or use alternate routes and public transport."
        : "Advice: Delay departure by 30–45 mins or switch to transit and alternate corridors.";
    } else if (isUnusual && obs < expected) {
      cause = weather === "snow"
        ? ("Sharp drop due to heavy snow")
        : ("Unusual traffic drop (possible incident or lane closure)");
      advice = lang === "fa"
        ? "Suggestion: Check route status before departure and use caution."
        : "Advice: Check route alerts before departing and drive with extra caution.";
    }

    const { delayMin, extraFuelPct } = calcImpact(obs, expected);
    document.getElementById("sim-cause").textContent = cause;
    document.getElementById("sim-impact").textContent =
      `Est. +${delayMin} min delay • ~+${extraFuelPct}% extra fuel`;
    document.getElementById("sim-advice").textContent = advice;
  }

  document.getElementById("btn-lang").addEventListener("click", () => {
    applyStaticTexts();
    updateInspector();
    renderChart();
    updateSimulator();
  });

  document.getElementById("hour-slider").addEventListener("input", e => {
    selectedIdx = Number(e.target.value);
    updateInspector();
    renderChart();
  });

  document.getElementById("btn-prev").addEventListener("click", () => {
    selectedIdx = Math.max(0, selectedIdx - 1);
    updateInspector();
    renderChart();
  });

  document.getElementById("btn-next").addEventListener("click", () => {
    selectedIdx = Math.min(series.length - 1, selectedIdx + 1);
    updateInspector();
    renderChart();
  });

  document.getElementById("btn-anomaly").addEventListener("click", () => {
    const anomIndices = series
      .map((r, i) => ({ r, i }))
      .filter(x => x.r.status === "Unusual" || Number(x.r.true_anomaly) === 1)
      .map(x => x.i);
    if (anomIndices.length) {
      const nextAnom = anomIndices.find(i => i > selectedIdx);
      selectedIdx = nextAnom !== undefined ? nextAnom : anomIndices[0];
      updateInspector();
      renderChart();
    }
  });

  document.getElementById("btn-sc1").addEventListener("click", () => {
    document.getElementById("sim-hour").value = "8";
    document.getElementById("sim-weather").value = "snow";
    document.getElementById("sim-obs").value = "5400";
    updateSimulator();
  });

  document.getElementById("btn-sc2").addEventListener("click", () => {
    document.getElementById("sim-hour").value = "0";
    document.getElementById("sim-weather").value = "clear";
    document.getElementById("sim-obs").value = "2600";
    updateSimulator();
  });

  document.getElementById("btn-sc3").addEventListener("click", () => {
    document.getElementById("sim-hour").value = "17";
    document.getElementById("sim-weather").value = "rain";
    document.getElementById("sim-obs").value = "1400";
    updateSimulator();
  });

  ["sim-hour", "sim-weather", "sim-obs"].forEach(id => {
    document.getElementById(id).addEventListener("input", updateSimulator);
    document.getElementById(id).addEventListener("change", updateSimulator);
  });

  applyStaticTexts();
  updateInspector();
  renderChart();
  updateSimulator();
})();
