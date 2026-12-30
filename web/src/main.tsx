import { createRoot } from "react-dom/client";
import { useEffect, useState, useRef } from "react";
import "./style.css";

type Sample = {
  id: string;
  repo: string;
  revision: string;
  issues: Record<string, string>;
};
type Hit = {
  path: string;
  rank: number;
  lines: [number, number];
  symbol: string;
  evidence: string[];
};
type Result = {
  queryId: string;
  files: Hit[];
  baseline: Hit[];
  elapsedNs: number;
};
async function call<T>(url: string, data?: unknown): Promise<T> {
  const signal = AbortSignal.timeout(15000);
  try {
    const res = await fetch(
      url,
      data === undefined
        ? { signal }
        : {
            signal,
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(data),
          },
    );
    if (!res.ok) {
      const error = await res.json().catch(() => null);
      throw Error(
        typeof error?.detail === "string"
          ? error.detail
          : "Request failed (" + res.status + ").",
      );
    }
    return await res.json();
  } catch (error) {
    if (signal.aborted)
      throw Error("The server took too long to respond. Retry the request.");
    if (error instanceof TypeError)
      throw Error("Cannot reach PatchPilot. Check the local server and retry.");
    if (error instanceof SyntaxError)
      throw Error("Unexpected server response. Retry the request.");
    throw error;
  }
}

function Source({
  sample,
  hit,
  result,
}: {
  sample: Sample;
  hit: Hit;
  result: Result;
}) {
  const [code, setCode] = useState("");
  const [status, setStatus] = useState("Loading source…");
  const [attempt, retry] = useState(0);
  const [opinion, vote] = useState("");
  const [saving, save] = useState(false);
  const [failed, fail] = useState(false);
  const focus = useRef<HTMLDivElement>(null);
  useEffect(() => {
    let active = true;
    setStatus("Loading source…");
    call<{ source: string }>(
      "/source/" + sample.id + "?path=" + encodeURIComponent(hit.path),
    )
      .then((r) => {
        if (active) {
          setCode(r.source);
          setStatus("");
        }
      })
      .catch(() => {
        if (active) setStatus("Source unavailable");
      });
    return () => {
      active = false;
    };
  }, [attempt]);
  useEffect(() => {
    if (code && focus.current)
      focus.current.scrollTop = Math.max(0, (hit.lines[0] - 5) * 24);
  }, [code]);
  async function feedback(choice: string) {
    save(true);
    fail(false);
    try {
      await call("/feedback", {
        queryId: result.queryId,
        path: hit.path,
        opinion: choice,
      });
      vote(choice);
    } catch {
      fail(true);
    } finally {
      save(false);
    }
  }
  const [a, b] = hit.lines;
  const terms = new Set(hit.evidence);
  return (
    <article>
      <div className="editor">
        <div className="bar">
          <strong>{hit.path}</strong>
          <span>
            Python · L{a}–{b}
          </span>
        </div>
        {status ? (
          <p>
            {status}{" "}
            {status === "Source unavailable" && (
              <button onClick={() => retry(attempt + 1)}>Retry</button>
            )}
          </p>
        ) : (
          <div
            className="code"
            tabIndex={0}
            ref={focus}
            aria-label="Source code"
          >
            {code.split("\n").map((line, i) => (
              <div key={i} className={i + 1 >= a && i < b ? "hot" : ""}>
                <i>{i + 1}</i>
                {line
                  .split(/(\b\w+\b)/)
                  .map((s, n) =>
                    terms.has(s.toLowerCase()) ? (
                      <mark key={n}>{s}</mark>
                    ) : /^(from|import|def|return|class|if|for|in|else)$/.test(
                        s,
                      ) ? (
                      <b key={n}>{s}</b>
                    ) : (
                      s
                    ),
                  )}
              </div>
            ))}
          </div>
        )}
        <div className="foot">
          <span>{hit.symbol}</span>
          <span>{sample.revision.slice(0, 8)}</span>
        </div>
      </div>
      <div className="details">
        <h3>Matching evidence</h3>
        <div className="tags">
          {hit.evidence.map((t) => (
            <code key={t}>{t}</code>
          ))}
        </div>
        <div className="feedback">
          <strong>Is this file relevant?</strong>
          <div>
            {["useful", "irrelevant", "unsure"].map((o) => (
              <button
                key={o}
                disabled={saving}
                aria-pressed={opinion === o}
                onClick={() => feedback(o)}
              >
                {o}
              </button>
            ))}
          </div>
        </div>
        <small role="status">
          {failed
            ? "Could not save. Select again to retry."
            : opinion
              ? "Review saved for this query."
              : ""}
        </small>
      </div>
    </article>
  );
}

function Explorer({ sample }: { sample: Sample }) {
  const ids = Object.keys(sample.issues);
  const initial = ids.at(-1)!;
  const [id, choose] = useState(initial);
  const [issue, edit] = useState(sample.issues[initial]);
  const [method, mode] = useState("fusion");
  const [result, setResult] = useState<Result>();
  const [selected, select] = useState(0);
  const [answer, reveal] = useState<{
    queryId: string;
    paths: string[];
    patch?: string;
  }>();
  const fix = answer?.queryId === result?.queryId ? answer : undefined;
  const [pending, busy] = useState(true);
  const [error, setError] = useState("");
  const [warnings, warn] = useState(0);
  const [revealError, reportError] = useState("");
  const request = { snapshot: sample.id, issue, method };
  function clear() {
    setResult(undefined);
    select(0);
    reveal(undefined);
    reportError("");
    setError("");
  }
  async function run() {
    clear();
    warn(0);
    busy(true);
    try {
      await call("/snapshots", { snapshot: sample.id });
      for (let n = 0; n < 100; n++) {
        const state = await call<{
          status: string;
          manifest?: { parseFailures: string[] };
        }>("/snapshots/" + sample.id);
        if (state.status === "ready") {
          warn(state.manifest!.parseFailures.length);
          break;
        }
        if (state.status === "failed" || n === 99)
          throw Error("Snapshot unavailable. Check local history.");
        await new Promise((r) => setTimeout(r, 250));
      }
      setResult(await call<Result>("/rank", request));
    } catch (e) {
      setError((e as Error).message);
    } finally {
      busy(false);
    }
  }
  useEffect(() => {
    void run();
  }, []);
  async function show() {
    if (fix) {
      reveal(undefined);
      return;
    }
    try {
      reportError("");
      if (!result) return;
      const data = await call<{ paths: string[]; patch?: string }>(
        "/reveal/" + sample.id + "/" + id,
        request,
      );
      reveal({ ...data, queryId: result.queryId });
    } catch (error) {
      reportError((error as Error).message);
    }
  }
  const hit = result?.files[selected];
  return (
    <main>
      <section>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            void run();
          }}
        >
          <div className="row">
            <label htmlFor="report">Issue report</label>
            <select
              aria-label="Sample issue"
              value={id}
              disabled={pending}
              onChange={(e) => {
                choose(e.target.value);
                edit(sample.issues[e.target.value]);
                clear();
              }}
            >
              {ids.map((k) => (
                <option key={k} value={k}>
                  {ids.length === 1 ? "Historical report" : "Sample " + k}
                </option>
              ))}
            </select>
          </div>
          <textarea
            disabled={pending}
            maxLength={4096}
            id="report"
            value={issue}
            onChange={(e) => {
              edit(e.target.value);
              clear();
            }}
          />
          <div className="actions">
            <select
              aria-label="Ranking method"
              disabled={pending}
              value={method}
              onChange={(e) => {
                mode(e.target.value);
                clear();
              }}
            >
              <option value="fusion">Rank fusion</option>
              <option value="bm25">BM25</option>
            </select>
            <button className="primary" disabled={pending || !issue.trim()}>
              {pending ? "Searching…" : error ? "Retry search" : "Find files →"}
            </button>
          </div>
        </form>
        <div aria-live="polite">
          {error && <p role="alert">{error}</p>}
          {warnings > 0 && <p>{warnings} files used fallback parsing.</p>}
          {result && (
            <>
              <div className="row">
                <h2>Ranked files</h2>
                <small>
                  {result.files.length} found ·{" "}
                  {(result.elapsedNs / 1e6).toFixed(2)} ms
                </small>
              </div>
              {!hit && <p>No matching files. Try a function or class name.</p>}
              {result.files.map((f, i) => (
                <button
                  className="hit"
                  aria-pressed={i === selected}
                  key={f.path}
                  onClick={() => select(i)}
                >
                  <span className="number">{i + 1}</span>
                  <span>
                    <strong>{f.path}</strong>
                    <small>
                      {f.symbol} · {f.lines.join("–")}
                    </small>
                  </span>
                  <small>
                    BM25{" "}
                    {result.baseline.find((b) => b.path === f.path)?.rank ??
                      "—"}
                  </small>
                </button>
              ))}
              {method === "fusion" && (
                <details>
                  <summary>BM25 baseline</summary>
                  {result.baseline.map((b) => (
                    <p key={b.path}>
                      {b.rank}. {b.path}
                    </p>
                  ))}
                </details>
              )}
              {issue === sample.issues[id] && (
                <div className="answer">
                  <button onClick={show}>
                    {fix ? "Hide" : revealError ? "Retry" : "Reveal"}{" "}
                    {sample.id === "trailbook"
                      ? "expected files"
                      : "historical fix"}
                  </button>
                  {revealError && <p role="alert">{revealError}</p>}
                  {fix?.paths.map((p) => (
                    <p key={p}>{p}</p>
                  ))}
                  {fix?.patch && (
                    <details>
                      <summary>View historical diff</summary>
                      <pre tabIndex={0}>{fix.patch}</pre>
                    </details>
                  )}
                </div>
              )}
            </>
          )}
        </div>
      </section>
      {result && hit ? (
        <Source
          key={result.queryId + hit.path}
          hit={hit}
          sample={sample}
          result={result}
        />
      ) : (
        <article className="empty">
          {pending
            ? "Reading snapshot…"
            : "Run a search to inspect matching code."}
        </article>
      )}
    </main>
  );
}

function App() {
  const [samples, setSamples] = useState<Sample[]>([]);
  const [index, pick] = useState(0);
  const [error, fail] = useState(false);
  useEffect(() => {
    call<Sample[]>("/samples")
      .then(setSamples)
      .catch(() => fail(true));
  }, []);
  const s = samples[index];
  return (
    <>
      <header>
        <div>
          <svg width="32" height="32" viewBox="0 0 32 32" aria-hidden="true">
            <rect width="32" height="32" rx="9" fill="#15644e" />
            <path fill="white" d="M6 17 26 6 15 26l-2-7 7-7-8 5z" />
          </svg>
          PatchPilot
        </div>
        <small>Local workspace</small>
      </header>
      {s ? (
        <div className="wrap">
          <div className="heading">
            <div>
              <small>
                {index
                  ? "SWE-bench · Historical"
                  : "Trailbook · Synthetic demo"}
              </small>
              <h1>Issue explorer</h1>
            </div>
            <label>
              Snapshot
              <select value={index} onChange={(e) => pick(+e.target.value)}>
                {samples.map((s, i) => (
                  <option value={i} key={s.id}>
                    {s.repo}
                    {i > 0 ? " #" + s.id.split("-").at(-1) : ""} ·{" "}
                    {s.revision.slice(0, 8)}
                  </option>
                ))}
              </select>
            </label>
          </div>
          <Explorer key={s.id} sample={s} />
        </div>
      ) : (
        <p>
          {error ? (
            <button onClick={() => location.reload()}>
              Retry loading samples
            </button>
          ) : (
            "Loading workspace…"
          )}
        </p>
      )}
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
