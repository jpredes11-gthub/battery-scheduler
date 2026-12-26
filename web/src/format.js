export const ZONE_NAMES = {
  "N.Y.C.": "New York City",
  LONGIL: "Long Island",
  WEST: "West (Buffalo)",
  GENESE: "Genesee (Rochester)",
  CENTRL: "Central (Syracuse)",
  NORTH: "North",
  "MHK VL": "Mohawk Valley",
  CAPITL: "Capital (Albany)",
  "HUD VL": "Hudson Valley",
  MILLWD: "Millwood",
  DUNWOD: "Dunwoodie",
};

export const dollars = (value) =>
  value.toLocaleString("en-US", { style: "currency", currency: "USD" });

// Read the hour straight from the text, such as "2026-11-02T17:00:00-05:00".
// Using Date would convert it to the viewer's own time zone.
export function hourLabel(start) {
  const hour = Number(start.slice(11, 13));
  return `${hour % 12 || 12} ${hour < 12 ? "AM" : "PM"}`;
}

export function actionFor(hour) {
  if (hour.charge_mw > 0) return "charge";
  if (hour.discharge_mw > 0) return "sell";
  return "idle";
}

export const ACTIONS = {
  charge: { label: "Charging", color: "var(--charge)" },
  sell: { label: "Selling", color: "var(--sell)" },
  idle: { label: "Waiting", color: "var(--idle)" },
};
