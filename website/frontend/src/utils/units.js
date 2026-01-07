// src/utils/units.js
const KWH_KEYS = new Set([
	"Total_Consumption",
	"Total_Production",
	"Reserve_Amount",
	"Avg_Reserve_Amount",
	"Total_Energy_Generated",
	"Theoretical_Panel_Production",
	"Exact_Panel_Production",
]);

export function toKWh(wh) {
	const n = Number(wh);
	return Number.isFinite(n) ? n / 1000 : 0;
}

export function normalizeRowUnits(row) {
	const src = Array.isArray(row) ? row : [];
	const out = { ...row };
	for (const key of Object.keys(out)) {
		if (KWH_KEYS.has(key)) out[key] = toKWh(out[key]).toFixed(3);
	}
	return out;
}

export function normalizeRowsUnits(rows) {
	return (Array.isArray(rows) ? rows : []).map(normalizeRowUnits);
}

// utils/units.js (or utils/format.js)
export function toPercent(x, dp = 0) {
	const n = Number(x);
	if (!Number.isFinite(n)) return 0;
	return +(n * 100).toFixed(dp); // returns a number
}

export function formatPercent(x, dp = 0) {
	return `${toPercent(x, dp)}%`;
}
