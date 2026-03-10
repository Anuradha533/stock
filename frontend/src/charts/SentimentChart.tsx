import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import type { SentimentPoint } from '../types';

export function SentimentChart({ data }: { data: SentimentPoint[] }) {
  const rows = data.map((d) => ({ ...d, date: d.date.slice(0, 10) }));
  return (
    <div className="h-[280px] rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <h3 className="mb-2 text-lg font-semibold text-slate-800">News Sentiment Trend</h3>
      <ResponsiveContainer width="100%" height="86%">
        <AreaChart data={rows}>
          <CartesianGrid stroke="#e2e8f0" strokeDasharray="3 3" />
          <XAxis dataKey="date" tick={{ fill: '#334155', fontSize: 11 }} />
          <YAxis tick={{ fill: '#334155' }} />
          <Tooltip />
          <Area type="monotone" dataKey="avg_sentiment" stroke="#4ecdc4" fill="#4ecdc455" />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}
