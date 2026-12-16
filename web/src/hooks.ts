import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect } from "react";

import { api, type Lane, type SettingsView } from "./api";

export const useSettings = () => useQuery({ queryKey: ["settings"], queryFn: api.settings });

/** Checked again whenever the user comes back to this page, since they sign in somewhere else. */
export const useClaude = () => useQuery({ queryKey: ["claude"], queryFn: api.claude });

/** Longer than any pause between emails, so the job is waiting for its sending hours. */
export const LONG_WAIT = 180;

/** Background jobs, followed closely while they run. */
const useJobs = () =>
  useQuery({
    queryKey: ["jobs"],
    queryFn: api.jobs,
    refetchInterval: ({ state: { data } }) =>
      data?.research?.running || data?.mail?.running ? 1000 : false,
  }).data;

export const useJob = (lane: Lane) => useJobs()?.[lane] ?? null;

/** Each lane runs one job at a time, so buttons that start one are disabled while this is true. */
export const useBusy = (lane: Lane) => useJob(lane)?.running ?? false;

/** Refreshes `key` when a job finishes, and every few seconds while one is making changes. */
function useLive<T>(key: string, fetch: () => Promise<T>) {
  const client = useQueryClient();
  const jobs = [useJob("research"), useJob("mail")];
  const changing = jobs.some((job) => job?.running && job.cooldown < LONG_WAIT);
  useEffect(() => {
    if (!changing) void client.invalidateQueries({ queryKey: [key] });
  }, [client, changing, key]);
  return useQuery({ queryKey: [key], queryFn: fetch, refetchInterval: changing ? 3000 : false });
}

/** Companies, emails and replies. */
export const useDashboard = () => useLive("dashboard", api.dashboard);

/** How Claude reads the resume. */
export const useProfile = () => useLive("profile", api.profile);

/** Start a background job and begin following it. */
export function useStartJob<T>(start: (input: T) => Promise<unknown>) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: start,
    onSuccess: () =>
      Promise.all([
        client.invalidateQueries({ queryKey: ["jobs"] }),
        // Sending a batch also saves the hours it was given.
        client.invalidateQueries({ queryKey: ["settings"] }),
      ]),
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
