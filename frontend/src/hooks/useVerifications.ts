import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "@/lib/api";

export function useVerifications() {
  return useQuery({
    queryKey: ["verifications"],
    queryFn: async () => {
      const { data } = await api.get("/verification/pending");
      return data;
    },
    staleTime: 15_000,
  });
}

export function useApproveSignal() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (params: {
      verificationId: string;
      risk_acknowledged: boolean;
      disclaimer_acknowledged: boolean;
      decision_reason?: string;
    }) => {
      const { verificationId, ...body } = params;
      const { data } = await api.post(`/verification/${verificationId}/approve`, body);
      return data;
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["verifications"] });
      qc.invalidateQueries({ queryKey: ["signals"] });
    },
  });
}

export function useRejectSignal() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (params: { verificationId: string; decision_reason?: string }) => {
      const { verificationId, ...body } = params;
      const { data } = await api.post(`/verification/${verificationId}/reject`, body);
      return data;
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["verifications"] });
      qc.invalidateQueries({ queryKey: ["signals"] });
    },
  });
}
