/** The server's API. These types mirror the models in `src/jawbber`. */

export type ContactKind = "leader" | "hiring" | "recruiter";
export type Status = "replied" | "delivered" | "sent" | "bounced" | "new";

export interface Contact {
  id: number;
  name: string;
  title: string;
  kind: ContactKind;
  source_url: string;
  address: string;
  status: Status;
}

export interface Company {
  id: number;
  name: string;
  domain: string;
  city: string;
  sector: string;
  /** A listed job that fits, if Claude found one. */
  opening: string;
  opening_url: string;
  /** Which of the roles the user wants it fits. */
  fit_role: string;
  reason: string;
  included: boolean;
  researched: boolean;
  status: Status;
  contacts: Contact[];
}

export interface Email {
  id: number;
  company: string;
  recipient: string;
  address: string;
  subject: string;
  status: Status;
  sent_at: string;
}

export interface Reply {
  message_id: string;
  company: string;
  sender: string;
  subject: string;
  received_at: string;
  automatic: boolean;
}

export interface Search {
  roles: string[];
  /** Empty means every city. */
  cities: string[];
  details: string;
  limit: number;
}

/** How Claude reads the resume. Users can correct it. */
export interface Profile {
  summary: string;
  /** Roles Claude suggests. */
  roles: string[];
}

export interface Dashboard {
  companies: Company[];
  emails: Email[];
  replies: Reply[];
  last_search: Search | null;
}

export interface Draft {
  contact_id: number;
  company: string;
  recipient: string;
  address: string;
  subject: string;
  body: string;
}

export interface Job {
  label: string;
  running: boolean;
  /** By the user, before it was finished. */
  stopped: boolean;
  done: number;
  total: number;
  log: string[];
  error: string;
  /** Seconds until the next step, while it pauses on purpose. */
  cooldown: number;
  /** An estimate, for jobs that pace themselves. */
  seconds_left: number | null;
}

/** Claude's work and Gmail's run side by side. Each does one job at a time. */
export type Lane = "research" | "mail";

/** Emails go out between these times, on weekdays. Such as "08:00". */
export interface Hours {
  start: string;
  end: string;
}

export interface Template {
  subject: string;
  body: string;
}

export interface Settings {
  full_name: string;
  phone: string;
  link: string;
  gmail_address: string;
  model: string;
  daily_limit: number;
  blocked_domains: string[];
  /** The hours chosen for the last batch. Null means it went out right away. */
  send_window: Hours | null;
  templates: Record<ContactKind, Template>;
}

/** Who is signed in to Claude Code on this computer. */
export interface ClaudeAccount {
  installed: boolean;
  signed_in: boolean;
  email: string;
  plan: string;
}

export interface Setup {
  gmail: boolean;
  name: boolean;
  resume: boolean;
}

export interface SettingsView {
  settings: Settings;
  setup: Setup;
  cities: string[];
  models: string[];
  placeholders: string[];
  /** The shortest and longest pause between emails. */
  pause_seconds: [number, number];
}

async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  const init: RequestInit = { method };
  if (body instanceof Blob) {
    init.headers = { "Content-Type": body.type };
    init.body = body;
  } else if (body !== undefined) {
    init.headers = { "Content-Type": "application/json" };
    init.body = JSON.stringify(body);
  }
  const response = await fetch(`/api${path}`, init).catch(() => {
    throw new Error("Jawbber isn't running. Start it again from your terminal.");
  });
  if (!response.ok) throw new Error(await explain(response));
  return (response.status === 204 ? undefined : await response.json()) as T;
}

/** The server sends a sentence for problems people can fix, and a list for invalid fields. */
async function explain(response: Response): Promise<string> {
  const { detail } = await response.json().catch(() => ({ detail: undefined }));
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) return `${detail[0].loc.at(-1)}: ${detail[0].msg}`;
  return "Something went wrong. Check the terminal where Jawbber is running.";
}

export const api = {
  dashboard: () => request<Dashboard>("GET", "/dashboard"),
  settings: () => request<SettingsView>("GET", "/settings"),
  claude: () => request<ClaudeAccount>("GET", "/claude"),
  profile: () => request<Profile | null>("GET", "/profile"),
  jobs: () => request<Record<Lane, Job | null>>("GET", "/jobs"),
  drafts: (size: number, scheduled: boolean) =>
    request<Draft[]>("GET", `/drafts?size=${size}&scheduled=${scheduled}`),

  saveSettings: (settings: Settings) => request<SettingsView>("PUT", "/settings", settings),
  connectGmail: (account: { address: string; app_password: string }) =>
    request<SettingsView>("PUT", "/gmail", account),
  uploadResume: (pdf: File) => request<SettingsView>("PUT", "/resume", pdf),
  readResume: () => request<Job>("POST", "/profile"),
  correctProfile: (profile: Profile) => request<Profile>("PUT", "/profile", profile),

  findOpenings: (search: Search) => request<Job>("POST", "/searches", search),
  findPeople: () => request<Job>("POST", "/people"),
  includeCompany: ({ id, included }: { id: number; included: boolean }) =>
    request<void>("PATCH", `/companies/${id}`, { included }),
  addRecruiter: (recruiter: { name: string; company: string; role: string; domain: string }) =>
    request<Draft>("POST", "/recruiters", recruiter),

  send: (batch: { contact_ids: number[]; sample?: boolean; window?: Hours | null }) =>
    request<Job>("POST", "/batches", batch),
  checkInbox: () => request<Job>("POST", "/inbox/check"),
  /** Stops the job or, if it has finished, dismisses it. */
  endJob: (lane: Lane) => request<void>("DELETE", `/jobs/${lane}`),
};
