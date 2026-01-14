// src/components/analytics/hooks/useAnalyticsData.js
import { useEffect, useMemo, useState } from "react";
import api from "../../../api/axios";
import { normalizeRowsUnits } from "../../../utils/units"

function safeNum(v) {
  const n = Number(v);
  return Number.isFinite(n) ? n : 0;
}

function sum(rows, key) {
  return (rows || []).reduce((acc, r) => acc + safeNum(r?.[key]), 0);
}

function avg(rows, key) {
  if (!rows?.length) return 0;
  return sum(rows, key) / rows.length;
}

function lastNDescToAsc(rows, n) {
  // backend usually returns DESC; charts prefer ASC
  return (rows || []).slice(0, n).reverse();
}

export function useAnalyticsData(monitorId) {
  const [data, setData] = useState(null);
  const [err, setErr] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!monitorId) return;

    setLoading(true);
    setErr("");

    // IMPORTANT: keep it simple and reliable: fetch all, then slice/filter client-side
    api
      .get(`/api/monitor/${monitorId}/data`)
      .then((res) => setData(res.data))
      .catch((e) => setErr(e?.response?.data?.message || "Failed to load analytics data."))
      .finally(() => setLoading(false));
  }, [monitorId]);

  const computed = useMemo(() => {
    const consD = normalizeRowsUnits(data?._computed_energy_consumption_daily) || [];
    const prodD = normalizeRowsUnits(data?._computed_energy_production_daily) || [];
    const resD = normalizeRowsUnits(data?._computed_energy_reserves_daily) || [];
    const envD = normalizeRowsUnits(data?._computed_environmental_data_daily) || [];
    const solD = normalizeRowsUnits(data?._computed_solar_panel_data_daily) || [];

    const consM = normalizeRowsUnits(data?._computed_energy_consumption_monthly) || [];
    const prodM = normalizeRowsUnits(data?._computed_energy_production_monthly) || [];
    const resM = normalizeRowsUnits(data?._computed_energy_reserves_monthly) || [];
    const envM = normalizeRowsUnits(data?._computed_environmental_data_monthly) || [];
    const solM = normalizeRowsUnits(data?._computed_solar_panel_data_monthly) || [];

    const consY = normalizeRowsUnits(data?._computed_energy_consumption_yearly) || [];
    const prodY = normalizeRowsUnits(data?._computed_energy_production_yearly) || [];
    const resY = normalizeRowsUnits(data?._computed_energy_reserves_yearly) || [];
    const envY = normalizeRowsUnits(data?._computed_environmental_data_yearly) || [];
    const solY = normalizeRowsUnits(data?._computed_solar_panel_data_yearly) || [];

    const resDNorm = (resD || []).map(r => ({
      ...r,
      Reserve_Amount: safeNum(r?.Reserve_Amount),
    }));

    const resMNorm = (resM || []).map(r => ({
      ...r,
      Reserve_Amount: safeNum(r?.Avg_Reserve_Amount), // alias
    }));

    const resYNorm = (resY || []).map(r => ({
      ...r,
      Reserve_Amount: safeNum(r?.Avg_Reserve_Amount), // alias
    }));
    
    // Recent windows (daily)
    const cons7 = lastNDescToAsc(consD, 7);
    const cons30 = lastNDescToAsc(consD, 30);
    const prod7 = lastNDescToAsc(prodD, 7);
    const prod30 = lastNDescToAsc(prodD, 30);

    const solar7 = lastNDescToAsc(solD, 7);
    const env7 = lastNDescToAsc(envD, 7);
    const reserves7 = lastNDescToAsc(resDNorm, 7);

    // Metrics (pick what you actually have in tables)
    const todayCons = safeNum(consD?.[0]?.Total_Consumption);
    const todayProd = safeNum(prodD?.[0]?.Total_Production);
    const todayRes = safeNum(resD?.[0]?.Reserve_Amount);

    const solarTodayGenerated = safeNum(solD?.[0]?.Total_Energy_Generated);
    const solarTodayEff = safeNum(solD?.[0]?.Panel_Efficiency);

    const net7 = cons7.map((r, i) => ({
      x: r?.Timestamp || r?.Date,
      y: safeNum(prod7?.[i]?.Total_Production) - safeNum(r?.Total_Consumption),
    }));

    return {
      consD, prodD, resD: resDNorm, envD, solD,
      consM, prodM, resM: resMNorm, envM, solM,
      consY, prodY, resY: resYNorm, envY, solY,

      // for charts
      cons7, cons30, prod7, prod30, solar7, reserves7, net7,

      // headline numbers
      todayCons, todayProd, todayRes,
      solarTodayGenerated, solarTodayEff,

      // month-to-date using daily slices (good enough visually)
      mtdCons: sum(cons30, "Total_Consumption"),
      mtdProd: sum(prod30, "Total_Production"),
    };
  }, [data]);

  return { raw: data, ...computed, loading, err };
}
