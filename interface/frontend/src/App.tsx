import React, { useEffect, useState } from "react";
import {
  BookOpen,
  CheckCircle2,
  Cpu,
  Download,
  FileText,
  FlaskConical,
  GitBranch,
  Layers,
  LayoutDashboard,
  AlertTriangle,
  Upload,
} from "lucide-react";
import {
  fetchBenchmarks,
  fetchDictionaries,
  fetchDictionaryDetail,
  fetchHealth,
  fetchModels,
  processDictionary,
  runBenchmarks,
  submitCorrection,
  updateGenomeRule,
  uploadDictionary,
} from "./services/api";

type TabId =
  | "overview"
  | "workspace"
  | "transcription"
  | "genome"
  | "parsing"
  | "review"
  | "export"
  | "benchmarks"
  | "models"
  | "docs";

const TABS: { id: TabId; label: string; icon: React.ReactNode }[] = [
  { id: "overview", label: "Research Overview", icon: <LayoutDashboard className="w-4 h-4" /> },
  { id: "workspace", label: "Dictionary Workspace", icon: <Upload className="w-4 h-4" /> },
  { id: "transcription", label: "Transcription (OCR)", icon: <FileText className="w-4 h-4" /> },
  { id: "genome", label: "Dictionary Genome", icon: <GitBranch className="w-4 h-4" /> },
  { id: "parsing", label: "Lexicographic Parsing", icon: <Layers className="w-4 h-4" /> },
  { id: "review", label: "Human Review", icon: <AlertTriangle className="w-4 h-4" /> },
  { id: "export", label: "MDF Export", icon: <Download className="w-4 h-4" /> },
  { id: "benchmarks", label: "Benchmark Studio", icon: <FlaskConical className="w-4 h-4" /> },
  { id: "models", label: "Models & Resources", icon: <Cpu className="w-4 h-4" /> },
  { id: "docs", label: "Documentation", icon: <BookOpen className="w-4 h-4" /> },
];

export default function App() {
  const [activeTab, setActiveTab] = useState<TabId>("overview");
  const [health, setHealth] = useState<any>(null);
  const [models, setModels] = useState<any[]>([]);
  const [dictionaries, setDictionaries] = useState<any[]>([]);
  const [selectedId, setSelectedId] = useState<string>("");
  const [detail, setDetail] = useState<any>(null);
  const [benchmarks, setBenchmarks] = useState<any[]>([]);
  const [selectedProv, setSelectedProv] = useState<any>(null);
  const [busy, setBusy] = useState<string>("");
  const [error, setError] = useState<string>("");

  // Upload form state
  const [newId, setNewId] = useState("");
  const [newTitle, setNewTitle] = useState("");
  const [newLangs, setNewLangs] = useState("en");
  const [glossMarker, setGlossMarker] = useState("ge");
  const [pdfFile, setPdfFile] = useState<File | null>(null);
  const [introFile, setIntroFile] = useState<File | null>(null);

  // Correction form
  const [corrTargetId, setCorrTargetId] = useState("");
  const [corrOrig, setCorrOrig] = useState("");
  const [corrNew, setCorrNew] = useState("");
  const [ruleProposals, setRuleProposals] = useState<any[]>([]);

  async function loadInitial() {
    try {
      const [h, m, d, b] = await Promise.all([
        fetchHealth().catch(() => null),
        fetchModels().catch(() => ({ backends: [] })),
        fetchDictionaries().catch(() => []),
        fetchBenchmarks().catch(() => ({ results: [] })),
      ]);
      setHealth(h);
      setModels(m.backends || []);
      setDictionaries(d || []);
      setBenchmarks(b.results || []);
      if (d?.length && !selectedId) {
        setSelectedId(d[0].dictionary_id);
      }
    } catch (e: any) {
      setError(e.message || "Failed to connect to ARGON backend");
    }
  }

  useEffect(() => {
    loadInitial();
  }, []);

  useEffect(() => {
    if (!selectedId) return;
    fetchDictionaryDetail(selectedId)
      .then(setDetail)
      .catch((e) => setError(e.message));
  }, [selectedId]);

  async function handleUpload(e: React.FormEvent) {
    e.preventDefault();
    if (!pdfFile || !newId.trim()) return;
    setBusy("Uploading dictionary PDF...");
    setError("");
    try {
      const fd = new FormData();
      fd.append("dictionary_id", newId.trim());
      fd.append("title", newTitle.trim() || newId.trim());
      fd.append("languages", newLangs);
      fd.append("gloss_language_marker", glossMarker);
      fd.append("pdf_file", pdfFile);
      if (introFile) fd.append("intro_file", introFile);
      await uploadDictionary(fd);
      await loadInitial();
      setSelectedId(newId.trim());
      setBusy("Running ARGON-COMBINED pipeline...");
      await processDictionary(newId.trim(), true, true);
      const updated = await fetchDictionaryDetail(newId.trim());
      setDetail(updated);
      setActiveTab("parsing");
    } catch (err: any) {
      setError(err.message);
    } finally {
      setBusy("");
    }
  }

  async function handleRunBenchmarks() {
    setBusy("Running reproducible benchmark suite...");
    try {
      const res = await runBenchmarks();
      setBenchmarks(res.results || []);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setBusy("");
    }
  }

  async function handleRuleStatus(ruleId: string, status: string) {
    if (!selectedId) return;
    await updateGenomeRule(selectedId, ruleId, status);
    const updated = await fetchDictionaryDetail(selectedId);
    setDetail(updated);
  }

  async function handleSubmitCorrection(e: React.FormEvent) {
    e.preventDefault();
    if (!selectedId || !corrNew.trim()) return;
    const res = await submitCorrection(selectedId, {
      target_type: "mdf_field",
      target_id: corrTargetId || "manual",
      original_value: corrOrig,
      corrected_value: corrNew,
    });
    setRuleProposals(res.rule_proposals || []);
    const updated = await fetchDictionaryDetail(selectedId);
    setDetail(updated);
  }

  const resData = detail?.result;
  const firstPage = resData?.transcription?.pages?.[0];

  return (
    <div className="min-h-screen bg-cream text-ink flex flex-col">
      {/* Top Research Header */}
      <header className="border-b border-warmbrown/15 bg-white/70 backdrop-blur-md sticky top-0 z-20">
        <div className="max-w-7xl mx-auto px-6 py-3.5 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl bg-warmbrown text-cream flex items-center justify-center font-serif font-bold text-lg">
              A
            </div>
            <div>
              <h1 className="font-serif text-lg font-semibold tracking-tight text-warmbrown">
                ARGON <span className="text-xs font-sans font-normal text-cognac ml-1">SIGTYP 2027 · Combined Task</span>
              </h1>
              <p className="text-xs text-warmbrown/70">
                Adaptive, Evidence-Grounded Collaborative Dictionary Digitization
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            {dictionaries.length > 0 && (
              <select
                value={selectedId}
                onChange={(e) => setSelectedId(e.target.value)}
                className="bg-offwhite border border-warmbrown/20 rounded-lg px-3 py-1.5 text-xs font-medium text-warmbrown"
              >
                {dictionaries.map((d) => (
                  <option key={d.dictionary_id} value={d.dictionary_id}>
                    {d.title || d.dictionary_id} ({d.num_pages}p)
                  </option>
                ))}
              </select>
            )}
            <span className="glass-pill">
              {health ? (health.cuda_available ? "GPU Active" : "CPU Mode") : "Connecting..."}
            </span>
          </div>
        </div>
      </header>

      <div className="max-w-7xl mx-auto w-full flex-1 flex gap-6 px-6 py-6">
        {/* Sidebar Navigation */}
        <aside className="w-56 shrink-0 space-y-1">
          {TABS.map((t) => {
            const active = activeTab === t.id;
            return (
              <button
                key={t.id}
                onClick={() => setActiveTab(t.id)}
                className={`w-full flex items-center gap-2.5 px-3.5 py-2.5 rounded-xl text-sm transition-all text-left ${
                  active
                    ? "bg-warmbrown text-cream shadow-sm font-medium"
                    : "text-warmbrown/80 hover:bg-offwhite hover:text-warmbrown"
                }`}
              >
                {t.icon}
                <span>{t.label}</span>
              </button>
            );
          })}
        </aside>

        {/* Main Workspace */}
        <main className="flex-1 min-w-0 space-y-5">
          {busy && (
            <div className="glass-card p-3 border-skyblue/40 bg-skyblue/10 text-sm text-warmbrown font-medium">
              {busy}
            </div>
          )}
          {error && (
            <div className="glass-card p-3 border-maroon/40 bg-maroon/10 text-sm text-maroon">
              {error}
            </div>
          )}

          {activeTab === "overview" && (
            <div className="space-y-5">
              <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                <div className="glass-card p-4">
                  <div className="text-xs uppercase tracking-wider text-warmbrown/60">Registered Dictionaries</div>
                  <div className="text-2xl font-serif font-semibold text-warmbrown mt-1">{dictionaries.length}</div>
                </div>
                <div className="glass-card p-4">
                  <div className="text-xs uppercase tracking-wider text-warmbrown/60">Benchmark Runs</div>
                  <div className="text-2xl font-serif font-semibold text-cognac mt-1">{benchmarks.length}</div>
                </div>
                <div className="glass-card p-4">
                  <div className="text-xs uppercase tracking-wider text-warmbrown/60">Compute Mode</div>
                  <div className="text-lg font-medium text-garden mt-1">
                    {health ? `PyTorch ${health.torch}` : "Unavailable"}
                  </div>
                </div>
                <div className="glass-card p-4">
                  <div className="text-xs uppercase tracking-wider text-warmbrown/60">ST2027 Official CLI</div>
                  <div className="text-sm font-medium text-warmbrown mt-2">
                    {health?.st2027_eval_installed ? "Installed" : "Local Compatible Fallback"}
                  </div>
                </div>
              </div>

              <div className="glass-card p-6 space-y-3">
                <h2 className="font-serif text-lg font-semibold text-warmbrown">Three-Stage Decoupled Architecture</h2>
                <p className="text-sm text-warmbrown/80 leading-relaxed">
                  ARGON separates <strong>Argon-OCR</strong> (Subtask 1: Faithful Layout-Preserving Transcription),{" "}
                  <strong>Argon-LEX</strong> (Subtask 2: Dictionary Genome Induction & MDF Parsing), and{" "}
                  <strong>Argon-Combined</strong> (Evidence-Constrained Feedback & End-to-End Provenance).
                </p>
                {dictionaries.length === 0 && (
                  <div className="p-4 rounded-xl bg-offwhite border border-warmbrown/10 text-sm text-warmbrown/75">
                    No dictionaries uploaded yet. Open <strong>Dictionary Workspace</strong> to upload a PDF and optional introductory pages.
                  </div>
                )}
              </div>
            </div>
          )}

          {activeTab === "workspace" && (
            <form onSubmit={handleUpload} className="glass-card p-6 space-y-4 max-w-2xl">
              <h2 className="font-serif text-lg font-semibold text-warmbrown">Create & Process Dictionary Project</h2>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-medium text-warmbrown mb-1">Dictionary ID *</label>
                  <input
                    required
                    value={newId}
                    onChange={(e) => setNewId(e.target.value)}
                    placeholder="e.g. ibibio_1990"
                    className="w-full rounded-lg border border-warmbrown/20 bg-cream px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-warmbrown mb-1">Title</label>
                  <input
                    value={newTitle}
                    onChange={(e) => setNewTitle(e.target.value)}
                    placeholder="Ibibio-English Dictionary"
                    className="w-full rounded-lg border border-warmbrown/20 bg-cream px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-warmbrown mb-1">Languages (comma-separated)</label>
                  <input
                    value={newLangs}
                    onChange={(e) => setNewLangs(e.target.value)}
                    className="w-full rounded-lg border border-warmbrown/20 bg-cream px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-warmbrown mb-1">Primary Gloss Marker</label>
                  <select
                    value={glossMarker}
                    onChange={(e) => setGlossMarker(e.target.value)}
                    className="w-full rounded-lg border border-warmbrown/20 bg-cream px-3 py-2 text-sm"
                  >
                    <option value="ge">\ge (English Gloss)</option>
                    <option value="gn">\gn (National Language Gloss)</option>
                  </select>
                </div>
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-medium text-warmbrown mb-1">Dictionary PDF *</label>
                  <input
                    type="file"
                    accept=".pdf"
                    required
                    onChange={(e) => setPdfFile(e.target.files?.[0] || null)}
                    className="text-xs"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-warmbrown mb-1">Introductory / Usage PDF (optional)</label>
                  <input
                    type="file"
                    accept=".pdf"
                    onChange={(e) => setIntroFile(e.target.files?.[0] || null)}
                    className="text-xs"
                  />
                </div>
              </div>
              <button
                type="submit"
                className="px-5 py-2.5 rounded-xl bg-warmbrown text-cream text-sm font-medium hover:bg-cognac transition"
              >
                Upload & Run ARGON Pipeline
              </button>
            </form>
          )}

          {activeTab === "transcription" && (
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
              <div className="glass-card p-4 space-y-2">
                <div className="flex justify-between items-center">
                  <h3 className="font-serif font-semibold text-warmbrown">Source PDF Page 1</h3>
                  {firstPage && (
                    <span className="glass-pill">
                      {firstPage.num_columns} col · {firstPage.reading_order_mode}
                    </span>
                  )}
                </div>
                {selectedId ? (
                  <img
                    src={`/api/dictionaries/${encodeURIComponent(selectedId)}/page/1/image`}
                    alt="PDF Page 1"
                    className="w-full rounded-lg border border-warmbrown/15"
                  />
                ) : (
                  <div className="p-8 text-center text-sm text-warmbrown/60">Select or upload a dictionary.</div>
                )}
              </div>
              <div className="glass-card p-4 space-y-3">
                <h3 className="font-serif font-semibold text-warmbrown">Faithful Transcription (Argon-OCR)</h3>
                <div className="space-y-2 max-h-[600px] overflow-y-auto pr-1">
                  {(firstPage?.lines || []).map((ln: any) => (
                    <div
                      key={ln.line_id}
                      className={`p-2.5 rounded-lg border text-xs font-mono ${
                        ln.uncertain ? "border-maroon/40 bg-maroon/5" : "border-warmbrown/10 bg-cream/70"
                      }`}
                    >
                      <div className="flex justify-between text-[11px] text-warmbrown/60 mb-1">
                        <span>#{ln.order_index + 1} · col {ln.column_index + 1}</span>
                        <span>conf {(ln.confidence * 100).toFixed(0)}%</span>
                      </div>
                      <div className="text-ink break-words">{ln.marked_text}</div>
                    </div>
                  ))}
                  {!firstPage && <div className="text-sm text-warmbrown/60">No transcription available yet.</div>}
                </div>
              </div>
            </div>
          )}

          {activeTab === "genome" && (
            <div className="space-y-4">
              <div className="glass-card p-5 flex items-center justify-between">
                <div>
                  <h2 className="font-serif text-lg font-semibold text-warmbrown">Dictionary Genome Explorer</h2>
                  <p className="text-xs text-warmbrown/70">
                    {resData?.genome ? `${resData.genome.genome_id} · v${resData.genome.version}` : "No genome induced yet"}
                  </p>
                </div>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {(resData?.genome?.rules || []).map((r: any) => (
                  <div key={r.rule_id} className="glass-card p-4 space-y-2">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-mono text-cognac">{r.dimension.toUpperCase()}</span>
                      <span className="glass-pill">{r.status} · {(r.confidence * 100).toFixed(0)}%</span>
                    </div>
                    <h4 className="font-serif font-semibold text-warmbrown">{r.name}</h4>
                    <p className="text-xs text-warmbrown/80">{r.description}</p>
                    <div className="flex gap-2 pt-1">
                      <button
                        onClick={() => handleRuleStatus(r.rule_id, "confirmed")}
                        className="px-2.5 py-1 rounded-lg bg-garden text-white text-xs"
                      >
                        Confirm
                      </button>
                      <button
                        onClick={() => handleRuleStatus(r.rule_id, "conflicting")}
                        className="px-2.5 py-1 rounded-lg bg-maroon/15 text-maroon text-xs"
                      >
                        Flag Conflict
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {activeTab === "parsing" && (
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
              <div className="lg:col-span-2 glass-card p-5 space-y-3">
                <div className="flex items-center justify-between">
                  <h2 className="font-serif text-lg font-semibold text-warmbrown">Parsed MDF Entries</h2>
                  {resData?.validation && (
                    <span className="glass-pill text-garden">
                      {resData.validation.valid ? "MDF Valid" : "Validation Issues"} · {resData.validation.num_entries} entries
                    </span>
                  )}
                </div>
                <div className="space-y-3 max-h-[600px] overflow-y-auto">
                  {(resData?.mdf_document?.entries || []).map((entry: any) => (
                    <div key={entry.entry_id} className="p-3.5 rounded-xl bg-cream border border-warmbrown/15 space-y-1.5">
                      <div className="font-mono text-xs font-semibold text-cognac">\lx {entry.headword}</div>
                      {entry.fields.map((f: any, idx: number) => {
                        const prov = (resData.provenance_links || []).find(
                          (p: any) => p.mdf_entry_id === entry.entry_id && p.mdf_marker === f.marker && p.mdf_value === f.value
                        );
                        return (
                          <button
                            key={idx}
                            onClick={() => setSelectedProv(prov || { mdf_marker: f.marker, mdf_value: f.value, confidence: f.confidence })}
                            className="w-full text-left font-mono text-xs px-2 py-1 rounded hover:bg-offwhite flex justify-between"
                          >
                            <span>
                              <span className="text-maroon font-semibold">\{f.marker}</span> {f.value}
                            </span>
                            <span className="text-[10px] text-warmbrown/50">inspect →</span>
                          </button>
                        );
                      })}
                    </div>
                  ))}
                </div>
              </div>

              <div className="glass-card p-5 space-y-3">
                <h3 className="font-serif font-semibold text-warmbrown">Source Provenance Inspector</h3>
                {selectedProv ? (
                  <div className="space-y-2 text-xs">
                    <div><strong>Field:</strong> \{selectedProv.mdf_marker} {selectedProv.mdf_value}</div>
                    {selectedProv.page_number && <div><strong>Page:</strong> {selectedProv.page_number}</div>}
                    {selectedProv.selected_transcription && (
                      <div className="p-2 rounded bg-offwhite font-mono">{selectedProv.selected_transcription}</div>
                    )}
                    {selectedProv.bbox && (
                      <div className="text-warmbrown/70">
                        BBox: [{selectedProv.bbox.x0.toFixed(1)}, {selectedProv.bbox.y0.toFixed(1)}, {selectedProv.bbox.x1.toFixed(1)}, {selectedProv.bbox.y1.toFixed(1)}]
                      </div>
                    )}
                  </div>
                ) : (
                  <p className="text-xs text-warmbrown/70">Click any MDF field on the left to inspect its source transcription line and PDF bounding box.</p>
                )}
              </div>
            </div>
          )}

          {activeTab === "review" && (
            <div className="glass-card p-6 space-y-4 max-w-2xl">
              <h2 className="font-serif text-lg font-semibold text-warmbrown">Human Review & Correction-Driven Refinement</h2>
              <form onSubmit={handleSubmitCorrection} className="space-y-3">
                <input
                  value={corrTargetId}
                  onChange={(e) => setCorrTargetId(e.target.value)}
                  placeholder="Field/Entry ID (e.g. f1)"
                  className="w-full rounded-lg border border-warmbrown/20 bg-cream px-3 py-2 text-sm"
                />
                <input
                  value={corrOrig}
                  onChange={(e) => setCorrOrig(e.target.value)}
                  placeholder="Original prediction (e.g. \ge part. only)"
                  className="w-full rounded-lg border border-warmbrown/20 bg-cream px-3 py-2 text-sm"
                />
                <input
                  required
                  value={corrNew}
                  onChange={(e) => setCorrNew(e.target.value)}
                  placeholder="Corrected MDF field (e.g. \ps part.)"
                  className="w-full rounded-lg border border-warmbrown/20 bg-cream px-3 py-2 text-sm"
                />
                <button type="submit" className="px-4 py-2 rounded-xl bg-warmbrown text-cream text-sm">
                  Record Correction & Check Rule Proposals
                </button>
              </form>
              {ruleProposals.length > 0 && (
                <div className="p-3 rounded-xl bg-garden/10 border border-garden/30 text-xs space-y-1">
                  <div className="font-semibold text-garden">Proposed Reusable Genome Rule:</div>
                  {ruleProposals.map((p) => (
                    <div key={p.proposal_id}>{p.proposed_rule.name} (affects {p.affected_line_count} lines)</div>
                  ))}
                </div>
              )}
            </div>
          )}

          {activeTab === "export" && (
            <div className="glass-card p-6 space-y-4">
              <h2 className="font-serif text-lg font-semibold text-warmbrown">Official ST2027 Export & Validation</h2>
              {selectedId ? (
                <div className="flex gap-3">
                  <a
                    href={`/api/dictionaries/${encodeURIComponent(selectedId)}/export/mdf`}
                    download={`${selectedId}.mdf`}
                    className="px-4 py-2 rounded-xl bg-warmbrown text-cream text-sm font-medium"
                  >
                    Download .mdf
                  </a>
                  <a
                    href={`/api/dictionaries/${encodeURIComponent(selectedId)}/export/transcription`}
                    download={`${selectedId}.txt`}
                    className="px-4 py-2 rounded-xl bg-offwhite border border-warmbrown/20 text-warmbrown text-sm font-medium"
                  >
                    Download .txt Transcription
                  </a>
                </div>
              ) : (
                <div className="text-sm text-warmbrown/70">Select a processed dictionary first.</div>
              )}
            </div>
          )}

          {activeTab === "benchmarks" && (
            <div className="glass-card p-6 space-y-4">
              <div className="flex justify-between items-center">
                <div>
                  <h2 className="font-serif text-lg font-semibold text-warmbrown">Benchmark Studio (Measured Results)</h2>
                  <p className="text-xs text-warmbrown/70">Actual experimental runs on held-out dictionary fixtures.</p>
                </div>
                <button
                  onClick={handleRunBenchmarks}
                  className="px-4 py-2 rounded-xl bg-cognac text-white text-sm font-medium"
                >
                  Re-run Benchmarks
                </button>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-xs text-left">
                  <thead className="border-b border-warmbrown/20 text-warmbrown/70">
                    <tr>
                      <th className="py-2">Experiment</th>
                      <th>Dictionary</th>
                      <th>GCER</th>
                      <th>Entry F1</th>
                      <th>MDF Fields F1</th>
                      <th>ReadOrderErr</th>
                      <th>Runtime (s)</th>
                    </tr>
                  </thead>
                  <tbody>
                    {benchmarks.map((b, i) => (
                      <tr key={i} className="border-b border-warmbrown/10">
                        <td className="py-2 font-mono font-medium">{b.experiment}</td>
                        <td>{b.dictionary}</td>
                        <td>{b.gcer}</td>
                        <td>{b.entry_f1}</td>
                        <td className="font-semibold text-garden">{b.mdf_fields_f1}</td>
                        <td>{b.read_order_error}</td>
                        <td>{b.runtime_s}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {activeTab === "models" && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {models.map((m) => (
                <div key={m.id} className="glass-card p-4 space-y-1.5">
                  <div className="flex justify-between items-center">
                    <h4 className="font-serif font-semibold text-warmbrown">{m.name}</h4>
                    <span className={`glass-pill ${m.installed ? "text-garden" : "text-maroon"}`}>
                      {m.installed ? "Installed" : "Not Installed"}
                    </span>
                  </div>
                  <div className="text-xs text-warmbrown/75">License: {m.license} · CPU: {m.cpu_compatible ? "Yes" : "No"}</div>
                  <div className="text-xs text-warmbrown/60">Scripts: {(m.scripts || []).join(", ")}</div>
                </div>
              ))}
            </div>
          )}

          {activeTab === "docs" && (
            <div className="glass-card p-6 space-y-3 text-sm text-warmbrown/85">
              <h2 className="font-serif text-lg font-semibold text-warmbrown">ARGON Documentation Center</h2>
              <p>
                <strong>1. Argon-OCR (Subtask 1):</strong> Independently transcribes dictionary PDFs into layout-preserving text with{" "}
                <code>&lt;b&gt;</code> and <code>&lt;i&gt;</code> markup, preserving original diacritics and reading order.
              </p>
              <p>
                <strong>2. Argon-LEX (Subtask 2):</strong> Induces a versioned <em>Dictionary Genome</em> from introductions and page structure,
                then parses transcriptions into validated SIL MDF records (<code>\lx</code>, <code>\ps</code>, <code>\sn</code>, <code>\ge</code>, <code>\xv</code>, <code>\xe</code>, <code>\cf</code>).
              </p>
              <p>
                <strong>3. Argon-Combined:</strong> Connects both systems with evidence-constrained feedback and end-to-end PDF-to-MDF provenance.
              </p>
            </div>
          )}
        </main>
      </div>
    </div>
  );
}
