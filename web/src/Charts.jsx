import {
  Area, AreaChart, Bar, BarChart, CartesianGrid, ReferenceLine,
  ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import { ACTIONS, actionFor, dollars, hourLabel } from "./format.js";

const tick = { fill: "var(--muted)", fontSize: 12 };

function HourTooltip({ active, payload }) {
  if (!active || !payload?.length) return null;
  const hour = payload[0].payload;
  const power = hour.charge_mw || hour.discharge_mw;
  return (
    <div className="tooltip">
      <strong>{hourLabel(hour.start)}</strong>
      <div>{dollars(hour.price_per_mwh)} per MWh</div>
      <div>
        {ACTIONS[hour.action].label}
        {power > 0 && ` at ${power.toFixed(2)} MW`}
      </div>
      <div>{hour.stored_mwh.toFixed(2)} MWh stored after this hour</div>
    </div>
  );
}

export function Charts({ hours }) {
  // "index" keeps the two 1 AM hours apart on the day clocks go back.
  const data = hours.map((hour, index) => {
    const action = actionFor(hour);
    return { ...hour, index, action, fill: ACTIONS[action].color };
  });
  const xAxis = {
    dataKey: "index",
    tickFormatter: (index) => hourLabel(data[index].start),
    interval: "equidistantPreserveStart",
    minTickGap: 16,
    tick,
    tickLine: false,
    axisLine: { stroke: "var(--axis)" },
  };
  const yAxis = { tick, tickLine: false, axisLine: false, width: 48 };
  const margin = { top: 8, right: 8, bottom: 0, left: 0 };

  return (
    <>
      <section className="card">
        <div className="card-head">
          <h2>Price each hour ($ per MWh)</h2>
          <ul className="legend">
            {Object.values(ACTIONS).map(({ label, color }) => (
              <li key={label}>
                <span style={{ background: color }} />
                {label}
              </li>
            ))}
          </ul>
        </div>
        <ResponsiveContainer width="100%" height={280}>
          <BarChart data={data} margin={margin} barCategoryGap={2}>
            <CartesianGrid vertical={false} stroke="var(--grid)" />
            <XAxis {...xAxis} />
            <YAxis {...yAxis} tickFormatter={(value) => `$${value}`} />
            <ReferenceLine y={0} stroke="var(--axis)" />
            <Tooltip isAnimationActive={false} content={<HourTooltip />} cursor={{ fill: "var(--grid)" }} />
            <Bar dataKey="price_per_mwh" radius={[4, 4, 0, 0]} isAnimationActive={false} />
          </BarChart>
        </ResponsiveContainer>
      </section>

      <section className="card">
        <h2>Energy in the battery (MWh)</h2>
        <ResponsiveContainer width="100%" height={160}>
          <AreaChart data={data} margin={margin}>
            <CartesianGrid vertical={false} stroke="var(--grid)" />
            <XAxis {...xAxis} />
            <YAxis {...yAxis} />
            <Tooltip isAnimationActive={false} content={<HourTooltip />} cursor={{ stroke: "var(--axis)" }} />
            <Area
              dataKey="stored_mwh"
              stroke="var(--stored)"
              strokeWidth={2}
              fill="var(--stored)"
              fillOpacity={0.12}
              isAnimationActive={false}
            />
          </AreaChart>
        </ResponsiveContainer>
      </section>
    </>
  );
}
