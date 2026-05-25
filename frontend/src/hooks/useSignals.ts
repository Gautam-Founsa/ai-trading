import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "@/lib/api";

interface UseSignalsOptions {
  limit?: number;
  statusFilter?: string;
  symbol?: string;
}

export function useSignals(opts: UseSignalsOptions = {}) {
  const params = new URLSearchParams();
  if (opts.limit) params.set("page_size", String(opts.limit));
  if (opts.statusFilter) params.set("status", opts.statusFilter);
  if (opts.symbol) params.set("symbol", opts.symbol);

  return useQuery({
    queryKey: ["signals", opts],
    queryFn: async () => {
      const { data } = await api.get(`/signals?${params}`);
      return data;
    },
    staleTime: 30_000,
  });
}

export function useSignal(id: string) {
  return useQuery({
    queryKey: ["signal", id],
    queryFn: async () => {
      const { data } = await api.get(`/signals/${id}`);
      return data;
    },
    enabled: !!id,
  });
}
