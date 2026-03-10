import { pct } from '../utils/format';

export function PredictionGauge({ probability, confidence }: { probability: number; confidence: number }) {
  const deg = Math.round(probability * 180);
  const signal = probability >= 0.6 ? 'Bullish' : probability <= 0.4 ? 'Bearish' : 'Neutral';
  const confidenceBand = confidence >= 0.75 ? 'High' : confidence >= 0.6 ? 'Medium' : 'Low';
  const directionText =
    signal === 'Bullish'
      ? 'The model expects a higher close in the next 7 days.'
      : signal === 'Bearish'
        ? 'The model expects a lower close in the next 7 days.'
        : 'The model sees no strong directional edge over the next 7 days.';

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <h3 className="text-lg font-semibold text-slate-800">Prediction</h3>
      <div className="mt-4 flex flex-col items-center">
        <div className="relative h-32 w-64 overflow-hidden">
          <div className="absolute -bottom-32 left-0 h-64 w-64 rounded-full border-[18px] border-slate-200" />
          <div
            className="absolute -bottom-32 left-0 h-64 w-64 rounded-full border-[18px] border-blue-500"
            style={{ clipPath: `inset(0 ${180 - deg}px 0 0)` }}
          />
        </div>
        <p className="text-3xl font-bold text-blue-600">{pct(probability)}</p>
        <p className="text-sm text-slate-600">Confidence: {pct(confidence)}</p>
      </div>
      <div className="mt-4 rounded-lg bg-slate-50 p-3 text-sm text-slate-700">
        <p>
          <span className="font-semibold">Signal:</span> {signal} ({confidenceBand} confidence)
        </p>
        <p className="mt-1">{directionText}</p>
        <p className="mt-2 text-xs text-slate-500">
          This is a probability estimate for a 7-day direction, not a guaranteed outcome or financial advice.
        </p>
      </div>
    </div>
  );
}
