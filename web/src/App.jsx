import { useEffect, useState } from "react";
import { getDateRange, getSchedule } from "./api.js";
import { ZONE_NAMES } from "./format.js";
import { Results } from "./Results.jsx";

export default function App() {
  const [zone, setZone] = useState("N.Y.C.");
  const [date, setDate] = useState("");
  const [power, setPower] = useState("1");
  const [capacity, setCapacity] = useState("4");
  const [efficiency, setEfficiency] = useState("85");

  const [range, setRange] = useState(null);
  const [schedule, setSchedule] = useState(null);
  const [error, setError] = useState("");

  // When the zone changes, find out which days have prices.
  useEffect(() => {
    const controller = new AbortController();
    getDateRange(zone, controller.signal)
      .then((found) => {
        setRange(found);
        // Keep the chosen day if this zone has it. Otherwise use the latest day.
        setDate((day) => (day >= found.first && day <= found.last ? day : found.last));
      })
      .catch((problem) => {
        if (problem.name !== "AbortError") setError(problem.message);
      });
    return () => controller.abort();
  }, [zone]);

  // When any input changes, get a new schedule. The short delay avoids a request
  // per keystroke, and abort() stops an old answer from replacing a newer one.
  useEffect(() => {
    if (!date) return;
    const controller = new AbortController();
    const timer = setTimeout(() => {
      const params = {
        zone,
        date,
        power_mw: power,
        capacity_mwh: capacity,
        efficiency: Number(efficiency) / 100,
      };
      getSchedule(params, controller.signal)
        .then((result) => {
          setSchedule(result);
          setError("");
        })
        .catch((problem) => {
          if (problem.name === "AbortError") return;
          setSchedule(null);
          setError(problem.message);
        });
    }, 250);
    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [zone, date, power, capacity, efficiency]);

  return (
    <main>
      <header>
        <h1>Battery Scheduler</h1>
        <p>
          When should a grid battery charge, and when should it sell? This finds the most profitable
          plan for one day, using real New York electricity prices.
        </p>
      </header>

      <form className="card controls" onSubmit={(event) => event.preventDefault()}>
        <label>
          Zone
          <select value={zone} onChange={(event) => setZone(event.target.value)}>
            {Object.entries(ZONE_NAMES).map(([code, name]) => (
              <option key={code} value={code}>{name}</option>
            ))}
          </select>
        </label>
        <label>
          Date
          <input
            type="date"
            value={date}
            min={range?.first}
            max={range?.last}
            onChange={(event) => setDate(event.target.value)}
          />
        </label>
        <NumberInput label="Power (MW)" value={power} onChange={setPower} max="1000" />
        <NumberInput label="Capacity (MWh)" value={capacity} onChange={setCapacity} max="10000" />
        <NumberInput label="Efficiency (%)" value={efficiency} onChange={setEfficiency} max="100" />
      </form>

      {error && <p className="message" role="alert">{error}</p>}
      {!error && !schedule && <p className="message">Loading...</p>}
      {schedule && <Results schedule={schedule} />}

      <footer>
        Day-ahead prices from NYISO. Leaves out battery wear, fees and other income.
      </footer>
    </main>
  );
}

function NumberInput({ label, value, onChange, max }) {
  return (
    <label>
      {label}
      <input
        type="number"
        min="0"
        max={max}
        step="any"
        value={value}
        onChange={(event) => onChange(event.target.value)}
      />
    </label>
  );
}
