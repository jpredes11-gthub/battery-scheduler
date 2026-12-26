// Everything that talks to the Python API.

async function get(path, params, signal) {
  const response = await fetch(`/api${path}?${new URLSearchParams(params)}`, { signal });
  const body = await response.json().catch(() => null);
  if (response.ok) return body;

  const detail = body?.detail;
  if (typeof detail === "string") throw new Error(detail);
  // FastAPI describes invalid input as a list of problems.
  if (Array.isArray(detail)) throw new Error(`${detail[0].loc.at(-1)}: ${detail[0].msg}`);
  throw new Error("Can't reach the API. Check that the Python server is running.");
}

export const getDateRange = (zone, signal) => get("/date-range", { zone }, signal);
export const getSchedule = (params, signal) => get("/schedule", params, signal);
