import type { HealthResponse, JobRecord, JobSummary, SampleVideoInfo } from "../types/pipeline";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "/api/v1";

export function mediaAbsoluteUrl(mediaUrl: string): string {
  if (mediaUrl.startsWith("http")) return mediaUrl;
  const origin = API_BASE.replace(/\/api\/v1$/, "");
  return `${origin}${mediaUrl}`;
}

export async function fetchHealth(): Promise<HealthResponse> {
  const res = await fetch(`${API_BASE}/health`);
  if (!res.ok) throw new Error("Backend health check failed");
  return res.json();
}

export async function fetchSamples(): Promise<SampleVideoInfo[]> {
  const res = await fetch(`${API_BASE}/samples`);
  if (!res.ok) throw new Error("Failed to load sample videos");
  return res.json();
}

export async function fetchJobs(): Promise<JobSummary[]> {
  const res = await fetch(`${API_BASE}/jobs`);
  if (!res.ok) throw new Error("Failed to load jobs");
  return res.json();
}

export async function fetchJobDetail(jobId: string): Promise<JobRecord> {
  const res = await fetch(`${API_BASE}/jobs/${jobId}`);
  if (!res.ok) throw new Error(`Failed to load job ${jobId}`);
  return res.json();
}

async function parseError(res: Response, fallback: string): Promise<string> {
  try {
    const body = await res.json();
    if (body?.detail) return String(body.detail);
  } catch {
    // ignore JSON parse failure
  }
  return fallback;
}

export async function runSampleJob(
  sourceFilename: string,
  requestedCount: number,
  targetDurationSeconds: number
): Promise<JobRecord> {
  const res = await fetch(`${API_BASE}/jobs?background=true`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      source_filename: sourceFilename,
      requested_count: requestedCount,
      target_duration_seconds: targetDurationSeconds,
      use_sample: true
    })
  });
  if (!res.ok) throw new Error(await parseError(res, "Failed to run repurposing job"));
  return res.json();
}

export async function populateSampleJob(requestedCount: number): Promise<JobRecord> {
  const res = await fetch(
    `${API_BASE}/jobs/populate-sample?requested_count=${requestedCount}`,
    { method: "POST" }
  );
  if (!res.ok) throw new Error(await parseError(res, "Failed to populate sample job"));
  return res.json();
}

export async function uploadAndRunJob(
  file: File,
  requestedCount: number,
  targetDurationSeconds: number
): Promise<JobRecord> {
  const formData = new FormData();
  formData.append("file", file);
  formData.append("requested_count", String(requestedCount));
  formData.append("target_duration_seconds", String(targetDurationSeconds));

  const res = await fetch(`${API_BASE}/jobs/upload?background=true`, {
    method: "POST",
    body: formData
  });
  if (!res.ok) throw new Error(await parseError(res, "Failed to upload and run repurposing job"));
  return res.json();
}
