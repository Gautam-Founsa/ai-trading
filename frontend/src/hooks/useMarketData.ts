import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";

export function useMarketData(symbol: string) {
  return useQuery({
    queryKey: ["market", symbol],
    queryFn: async () => {
      const { data } = await api.get(`/market/overview/${symbol}`);
      return data;
    },
    enabled: !!symbol,
    staleTime: 60_000,
  });
}

export function useMarketScanner(assetClass: string = "crypto") {
  return useQuery({
    queryKey: ["scanner", assetClass],
    queryFn: async () => {
      const { data } = await api.get(`/market/scanner?asset_class=${assetClass}`);
      return data;
    },
    staleTime: 300_000,
  });
}

export function useSentiment(symbol: string) {
  return useQuery({
    queryKey: ["sentiment", symbol],
    queryFn: async () => {
      const { data } = await api.get(`/market/sentiment/${symbol}`);
      return data;
    },
    enabled: !!symbol,
    staleTime: 300_000,
  });
}
