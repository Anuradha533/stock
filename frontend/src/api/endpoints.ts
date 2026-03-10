import { api } from './client';
import type { DQ, MacroPoint, NewsItem, PredictResponse, PricePoint, SentimentPoint, Ticker } from '../types';

export const getTickers = async (): Promise<Ticker[]> => (await api.get('/tickers')).data;
export const getPrices = async (ticker: string): Promise<PricePoint[]> => (await api.get('/prices', { params: { ticker } })).data;
export const getNews = async (ticker: string): Promise<NewsItem[]> => (await api.get('/news', { params: { ticker } })).data;
export const getSentiment = async (ticker: string): Promise<SentimentPoint[]> =>
  (await api.get('/sentiment', { params: { ticker } })).data;
export const getMacro = async (): Promise<MacroPoint[]> => (await api.get('/macro')).data;
export const getDQ = async (ticker: string): Promise<DQ> => (await api.get('/dq', { params: { ticker } })).data;
export const runPipeline = async () => (await api.post('/pipeline/run')).data;
export const predict = async (ticker: string): Promise<PredictResponse> =>
  (await api.post('/predict', null, { params: { ticker } })).data;
