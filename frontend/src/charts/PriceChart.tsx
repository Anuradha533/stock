import { Area, Bar, CartesianGrid, ComposedChart, Line, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import type { PricePoint } from '../types';

export function PriceChart({ data }: { data: PricePoint[] }) {
  const closes = data.map((d) => d.close ?? 0);
  const rollingAvg = (i: number, window: number) => {
    if (i + 1 < window) return null;
    const slice = closes.slice(i + 1 - window, i + 1);
    return slice.reduce((acc, val) => acc + val, 0) / window;
  };

  const chartData = data.map((d, i) => ({
    ...d,
    date: d.date.slice(0, 10),
    ma20: rollingAvg(i, 20),
    ma50: rollingAvg(i, 50),
  }));

  return (
    <div className="h-[360px] w-full rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <h3 className="mb-2 text-lg font-semibold text-slate-800">Price + Moving Averages + Volume</h3>
      <ResponsiveContainer width="100%" height="90%">
        <ComposedChart data={chartData}>
          <CartesianGrid stroke="#e2e8f0" strokeDasharray="3 3" />
          <XAxis dataKey="date" tick={{ fill: '#334155', fontSize: 11 }} />
          <YAxis yAxisId="left" tick={{ fill: '#334155' }} />
          <YAxis yAxisId="right" orientation="right" tick={{ fill: '#64748b' }} />
          <Tooltip />
          <Area yAxisId="left" type="monotone" dataKey="close" stroke="#4ecdc4" fill="#4ecdc433" />
          <Line yAxisId="left" type="monotone" dataKey="ma20" stroke="#f6ae2d" dot={false} strokeWidth={2} />
          <Line yAxisId="left" type="monotone" dataKey="ma50" stroke="#ee4266" dot={false} strokeWidth={2} />
          <Bar yAxisId="right" dataKey="volume" fill="#1e90ff55" />
        </ComposedChart>
      </ResponsiveContainer>
    </div>
  );
}
