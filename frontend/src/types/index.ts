export type Ticker = {
  symbol: string;
  name?: string | null;
};

export type PricePoint = {
  date: string;
  open?: number;
  high?: number;
  low?: number;
  close?: number;
  adjusted_close?: number;
  volume?: number;
};

export type NewsItem = {
  headline: string;
  summary?: string | null;
  sentiment?: number | null;
  published_at: string;
  url?: string | null;
};

export type SentimentPoint = {
  date: string;
  avg_sentiment: number;
  mention_count: number;
};

export type MacroPoint = {
  date: string;
  cpi?: number | null;
  interest_rate?: number | null;
};

export type PredictResponse = {
  ticker: string;
  probability_up: number;
  confidence: number;
  model_version: string;
  feature_importance: Record<string, number>;
};

export type DQ = {
  overall_score: number;
  completeness_score: number;
  consistency_score: number;
  timeliness_score: number;
};
