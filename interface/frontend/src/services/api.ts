const API_BASE = "/api";

export async function fetchHealth() {
  const r = await fetch(`${API_BASE}/health`);
  if (!r.ok) throw new Error("Failed to fetch health");
  return r.json();
}

export async function fetchModels() {
  const r = await fetch(`${API_BASE}/models`);
  if (!r.ok) throw new Error("Failed to fetch models");
  return r.json();
}

export async function fetchDictionaries() {
  const r = await fetch(`${API_BASE}/dictionaries`);
  if (!r.ok) throw new Error("Failed to fetch dictionaries");
  return r.json();
}

export async function uploadDictionary(formData: FormData) {
  const r = await fetch(`${API_BASE}/dictionaries`, { method: "POST", body: formData });
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

export async function processDictionary(dictId: string, useGenome = true, useFeedback = true) {
  const r = await fetch(
    `${API_BASE}/dictionaries/${encodeURIComponent(dictId)}/process?use_genome=${useGenome}&use_constrained_feedback=${useFeedback}`,
    { method: "POST" }
  );
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

export async function fetchDictionaryDetail(dictId: string) {
  const r = await fetch(`${API_BASE}/dictionaries/${encodeURIComponent(dictId)}`);
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

export async function updateGenomeRule(dictId: string, ruleId: string, status: string, note?: string) {
  const r = await fetch(
    `${API_BASE}/dictionaries/${encodeURIComponent(dictId)}/genome/rules/${encodeURIComponent(ruleId)}`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ status, note }),
    }
  );
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

export async function submitCorrection(dictId: string, payload: Record<string, unknown>) {
  const r = await fetch(`${API_BASE}/dictionaries/${encodeURIComponent(dictId)}/corrections`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

export async function fetchBenchmarks() {
  const r = await fetch(`${API_BASE}/benchmarks`);
  if (!r.ok) throw new Error("Failed to fetch benchmarks");
  return r.json();
}

export async function runBenchmarks() {
  const r = await fetch(`${API_BASE}/benchmarks/run`, { method: "POST" });
  if (!r.ok) throw new Error("Failed to run benchmarks");
  return r.json();
}
