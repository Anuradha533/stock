import { useEffect, useMemo, useState } from 'react';

import { getDQ, getMacro, getNews, getPrices, getSentiment, getTickers, predict, runPipeline } from '../api/endpoints';
import { FeatureImportanceChart } from '../charts/FeatureImportanceChart';
import { PriceChart } from '../charts/PriceChart';
import { RSIChart } from '../charts/RSIChart';
import { SentimentChart } from '../charts/SentimentChart';
import { DQPanel } from '../components/DQPanel';
import { MacroPanel } from '../components/MacroPanel';
import { NewsFeed } from '../components/NewsFeed';
import { PredictionGauge } from '../components/PredictionGauge';
import type { DQ, MacroPoint, NewsItem, PredictResponse, PricePoint, SentimentPoint, Ticker } from '../types';

function computeRSI(prices: PricePoint[]) {
  const closes = prices.map((p) => p.close ?? 0);
  const out: Array<{ date: string; rsi: number }> = [];
  for (let i = 0; i < closes.length; i++) {
    if (i < 14) {
      out.push({ date: prices[i].date.slice(0, 10), rsi: 50 });
      continue;
    }
    let gains = 0;
    let losses = 0;
    for (let j = i - 13; j <= i; j++) {
      const d = closes[j] - closes[j - 1];
      if (d >= 0) gains += d;
      else losses -= d;
    }
    const rs = gains / Math.max(losses, 1e-6);
    out.push({ date: prices[i].date.slice(0, 10), rsi: 100 - 100 / (1 + rs) });
  }
  return out;
}

export default function DashboardPage() {
  const [tickers, setTickers] = useState<Ticker[]>([]);
  const [selected, setSelected] = useState('AAPL');
  const [prices, setPrices] = useState<PricePoint[]>([]);
  const [news, setNews] = useState<NewsItem[]>([]);
  const [sentiment, setSentiment] = useState<SentimentPoint[]>([]);
  const [macro, setMacro] = useState<MacroPoint[]>([]);
  const [dq, setDq] = useState<DQ | null>(null);
  const [prediction, setPrediction] = useState<PredictResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [status, setStatus] = useState('Idle');

  const rsiData = useMemo(() => computeRSI(prices).slice(-120), [prices]);

  const loadAll = async (ticker: string) => {
    setLoading(true);
    try {
      const [p, n, s, m, q] = await Promise.all([
        getPrices(ticker),
        getNews(ticker),
        getSentiment(ticker),
        getMacro(),
        getDQ(ticker),
      ]);
      setPrices(p);
      setNews(n);
      setSentiment(s);
      setMacro(m);
      setDq(q);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const boot = async () => {
      setStatus('Loading tickers...');
      const ts = await getTickers();
      setTickers(ts);
      const current = ts[0]?.symbol ?? selected;
      setSelected(current);
      await loadAll(current);
      setStatus('Ready');
    };
    boot().catch((e) => setStatus(`Error: ${String(e)}`));
  }, []);

  const runPrediction = async () => {
    setStatus('Running ingestion/training pipeline...');
    await runPipeline();
    setStatus('Running prediction...');
    const pred = await predict(selected);
    setPrediction(pred);
    await loadAll(selected);
    setStatus('Prediction complete');
  };

  return (
    <main className="min-h-screen bg-[radial-gradient(circle_at_top,_#f3f7ff,_#f8fafc_45%)] p-4 text-slate-800 md:p-6">
      <header className="mb-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
        <h1 className="text-xl font-bold md:text-2xl">Real-Time Multi-Source Stock Prediction Dashboard</h1>
        <p className="text-sm text-slate-600">{status}</p>
      </header>

      <section className="grid grid-cols-1 gap-4 xl:grid-cols-12">
        <div className="space-y-4 xl:col-span-2">
          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
            <label className="text-sm text-slate-600">Ticker</label>
            <select
              className="mt-2 w-full rounded border border-slate-300 bg-white px-3 py-2 text-slate-800"
              value={selected}
              onChange={async (e) => {
                const t = e.target.value;
                setSelected(t);
                await loadAll(t);
              }}
            >
              {tickers.map((t) => (
                <option key={t.symbol} value={t.symbol}>
                  {t.symbol}
                </option>
              ))}
            </select>
            <button
              className="mt-3 w-full rounded bg-blue-600 px-3 py-2 font-semibold text-white hover:bg-blue-700"
              onClick={runPrediction}
              disabled={loading}
            >
              RUN 7-DAY PREDICTION
            </button>
          </div>

          <PredictionGauge probability={prediction?.probability_up ?? 0} confidence={prediction?.confidence ?? 0} />
          <DQPanel dq={dq} />
        </div>

        <div className="space-y-4 xl:col-span-7">
          <PriceChart data={prices.slice(-180)} />
          <RSIChart data={rsiData} />
        </div>

        <div className="space-y-4 xl:col-span-3">
          <MacroPanel data={macro} />
          <SentimentChart data={sentiment.slice(-120)} />
          <NewsFeed items={news} />
        </div>
      </section>

      <section className="mt-4">
        <FeatureImportanceChart data={prediction?.feature_importance ?? {}} />
      </section>
    </main>
  );
}
