import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect } from "react";

import { api, type SettingsView } from "./api";

export const useSettings = () => useQuery({ queryKey: ["settings"], queryFn: api.settings });

/** Checked again whenever the user comes back to this page, since they sign in somewhere else. */
export const useClaude = () => useQuery({ queryKey: ["claude"], queryFn: api.claude });

/** The background job, followed closely while it runs. */
export const useJob = () =>
  useQuery({
    queryKey: ["job"],
    queryFn: api.job,
    refetchInterval: ({ state }) => (state.data?.running ? 1000 : false),
  }).data;

/** Only one job runs at a time, so buttons that start one are disabled while this is true. */
export const useBusy = () => useJob()?.running ?? false;

/** Refreshes `key` when a job finishes, and every few seconds while one runs. */
function useLive<T>(key: string, fetch: () => Promise<T>) {
  const client = useQueryClient();
  const busy = useBusy();
  useEffect(() => {
    if (!busy) void client.invalidateQueries({ queryKey: [key] });
  }, [client, busy, key]);
  return useQuery({ queryKey: [key], queryFn: fetch, refetchInterval: busy ? 3000 : false });
}

/** Companies, emails and replies. */
export const useDashboard = () => useLive("dashboard", api.dashboard).data;

/** How Claude reads the resume. */
export const useProfile = () => useLive("profile", api.profile);

/** Start a background job and begin following it. */
export function useStartJob<T>(start: (input: T) => Promise<unknown>) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: start,
    onSuccess: () => client.invalidateQueries({ queryKey: ["job"] }),
  });
}

/** Change a setting. The server answers with all of them. */
export function useChangeSettings<T>(change: (input: T) => Promise<SettingsView>) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: change,
    onSuccess: (view) => client.setQueryData(["settings"], view),
  });
}

/** "about 23 minutes", for estimates. */
export function duration(seconds: number): string {
  if (seconds < 60) return "under a minute";
  const minutes = Math.round(seconds / 60);
  return minutes === 1 ? "about a minute" : `about ${minutes} minutes`;
}
