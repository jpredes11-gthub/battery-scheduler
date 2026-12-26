import { Charts } from "./Charts.jsx";
import { ACTIONS, actionFor, dollars, hourLabel } from "./format.js";

// Total energy and its average price, counting bigger hours more.
function totals(hours, key) {
  const energy = hours.reduce((sum, hour) => sum + hour[key], 0);
  const money = hours.reduce((sum, hour) => sum + hour[key] * hour.price_per_mwh, 0);
  return { energy, average: energy > 0 ? money / energy : null };
}

function Stat({ label, value, note }) {
  return (
    <div className="card stat">
      <div className="stat-label">{label}</div>
      <div className="stat-value">{value}</div>
      <div className="stat-note">{note}</div>
    </div>
  );
}

export function Results({ schedule }) {
  const { hours, profit } = schedule;
  const bought = totals(hours, "charge_mw");
  const sold = totals(hours, "discharge_mw");
  const average = ({ average }) => (average === null ? "none" : `at ${dollars(average)} average`);

  return (
    <>
      <div className="stats">
        <Stat label="Best possible profit" value={dollars(profit)} note="if every price is known in advance" />
        <Stat label="Energy bought" value={`${bought.energy.toFixed(1)} MWh`} note={average(bought)} />
        <Stat label="Energy sold" value={`${sold.energy.toFixed(1)} MWh`} note={average(sold)} />
      </div>
      {bought.energy === 0 && (
        <p className="message">
          Prices didn't change enough that day to cover the energy lost, so the best plan is to do nothing.
        </p>
      )}

      <Charts hours={hours} />

      <details className="card">
        <summary>Show as a table</summary>
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>Hour</th>
                <th>Price</th>
                <th>Action</th>
                <th>Power (MW)</th>
                <th>Stored (MWh)</th>
              </tr>
            </thead>
            <tbody>
              {hours.map((hour) => (
                <tr key={hour.start}>
                  <td>{hourLabel(hour.start)}</td>
                  <td>{dollars(hour.price_per_mwh)}</td>
                  <td>{ACTIONS[actionFor(hour)].label}</td>
                  <td>{(hour.charge_mw || hour.discharge_mw).toFixed(2)}</td>
                  <td>{hour.stored_mwh.toFixed(2)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </>
  );
}
