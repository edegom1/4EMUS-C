export const j = async (url: string, init?: RequestInit) => {
  const r = await fetch(url, init);
  if (!r.ok) throw new Error((await r.json().catch(() => ({ detail: r.statusText }))).detail || r.statusText);
  return r.json();
};
export const post = (u: string, body?: unknown) =>
  j(u, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body ?? {}) });
export const patch = (u: string, body: unknown) =>
  j(u, { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
export const fileUrl = (pid: string, path: string) => `/api/projects/${pid}/file?path=${encodeURIComponent(path)}`;
export async function waitJob(id: string, on: (j: any) => void) {
  for (;;) {
    const job = await j(`/api/jobs/${id}`);
    on(job);
    if (job.status === "done" || job.status === "error") return job;
    await new Promise((r) => setTimeout(r, 1000));
  }
}
