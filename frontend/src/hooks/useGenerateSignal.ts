import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "@/lib/api";

export function useGenerateSignal() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (params: { symbol: string; timeframe: string }) => {
      const { data } = await api.post("/signals/generate", {
        symbol: params.symbol,
        timeframe: params.timeframe,
        include_sentiment: true,
        include_external_factors: true,
      });
      return data;
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["signals"] });
      qc.invalidateQueries({ queryKey: ["verifications"] });
    },
  });
}
