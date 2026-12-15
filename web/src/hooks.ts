import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect } from "react";

import { api, type SettingsView } from "./api";

export const useSettings = () => useQuery({ queryKey: ["settings"], queryFn: api.settings });

/** Checked again whenever the user comes back to this page, since they sign in somewhere else. */
export const useClaude = () => useQuery({ queryKey: ["claude"], queryFn: api.claude });

/** How Claude reads the resume. A job that reads it updates this when it finishes. */
export function useProfile() {
  const client = useQueryClient();
  const busy = useBusy();
  useEffect(() => {
    if (!busy) void client.invalidateQueries({ queryKey: ["profile"] });
  }, [client, busy]);
  return useQuery({ queryKey: ["profile"], queryFn: api.profile });
}

/** The background job, followed closely while it runs. */
export const useJob = () =>
  useQuery({
    queryKey: ["job"],
    queryFn: api.job,
    refetchInterval: ({ state }) => (state.data?.running ? 1000 : false),
  }).data;

/** Only one job runs at a time, so buttons that start one are disabled while this is true. */
export const useBusy = () => useJob()?.running ?? false;

/** Companies, emails and replies. Kept fresh while a job is changing them. */
export function useDashboard() {
  const client = useQueryClient();
  const busy = useBusy();
  useEffect(() => {
    if (!busy) void client.invalidateQueries({ queryKey: ["dashboard"] });
  }, [client, busy]);
  return useQuery({
    queryKey: ["dashboard"],
    queryFn: api.dashboard,
    refetchInterval: busy ? 3000 : false,
  }).data;
}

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
