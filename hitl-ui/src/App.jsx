import './index.css';
import React, { useState, useEffect } from 'react';

/* ========= helpers ========= */
function severityClass(sev = '') {
  return ['CRITICAL','HIGH','MEDIUM','LOW'].includes(sev.toUpperCase()) ? sev.toUpperCase() : 'MEDIUM';
}

function trustClass(score) {
  if (score >= 80) return 'green';
  if (score >= 50) return 'amber';
  return 'red';
}

function trustLabel(score) {
  if (score >= 80) return '✓ SECURE';
  if (score >= 50) return '⚠ REVIEW';
  return '✗ RISK';
}

function PipeStep({ label, state }) {
  return (
    <div className={`pipe-step ${state}`}>
      <span className="dot" />
      {label}
    </div>
  );
}

/* ── highlight vulnerable line in original code ── */
function CodeBlock({ code = '', highlightMode }) {
  const lines = code.split('\n');
  return (
    <pre>
      {lines.map((line, i) => {
        const isVuln  = highlightMode === 'vuln'  && /f['""].*\{|eval\(|exec\(|os\.system|input\(|password|secret|api.?key/i.test(line);
        const isPatch = highlightMode === 'patch' && /parameterized|placeholder|prepared|sanitize|escape|validate|environ\.get/i.test(line);
        return (
          <span
            key={i}
            className={isVuln ? 'line-vuln' : isPatch ? 'line-patch' : ''}
          >
            <span style={{ color: 'var(--text-muted)', userSelect: 'none', marginRight: '12px', fontSize: '11px' }}>
              {String(i + 1).padStart(3, ' ')}
            </span>
            {line}
            {'\n'}
          </span>
        );
      })}
    </pre>
  );
}

/* ========= main ========= */
export default function App() {
  const [data, setData]         = useState(null);
  const [error, setError]       = useState(null);
  const [loading, setLoading]   = useState(true);
  const [exploitOpen, setExploit] = useState(false);
  const [decided, setDecided]   = useState(false);
  const [decision, setDecision] = useState('');
  const [deciding, setDeciding] = useState(false);

  useEffect(() => {
    fetch('/api/hitl-payload')
      .then(r => r.json())
      .then(res => {
        if (res.status === 'ERROR') throw new Error(res.reason);
        setData(res);
      })
      .catch(e => setError(e.message || String(e)))
      .finally(() => setLoading(false));
  }, []);

  const handleDecision = async (d) => {
    setDeciding(true);
    try {
      await fetch('/api/hitl-decision', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ decision: d }),
      });
      setDecision(d);
      setDecided(true);
    } catch (e) {
      alert('Failed to submit decision: ' + e);
    } finally {
      setDeciding(false);
    }
  };

  const now = new Date().toLocaleString('en-US', { hour12: false });

  /* ── loading ── */
  if (loading) return (
    <div className="app-shell">
      <Topbar score={null} status="loading" />
      <div className="loader-screen">
        <div className="spinner" />
        <div className="loader-title">Fetching vulnerability payload…</div>
        <div className="loader-sub">Waiting for pipeline to complete Block 3</div>
      </div>
      <Footer time={now} />
    </div>
  );

  /* ── error ── */
  if (error) return (
    <div className="app-shell">
      <Topbar score={null} status="error" />
      <div className="loader-screen">
        <div className="error-icon">⚠</div>
        <div className="error-title">Pipeline payload unavailable</div>
        <div className="error-msg">{error}</div>
        <div className="loader-sub">Ensure the orchestrator has completed Block 2 and Block 3 before opening this page.</div>
      </div>
      <Footer time={now} />
    </div>
  );

  /* ── decided ── */
  if (decided) return (
    <div className="app-shell">
      <Topbar score={data?.trust_score} status="done" />
      <div className="decision-screen">
        <div className="decision-icon">{decision === 'ACCEPT' ? '🛡️' : '🚫'}</div>
        <div className={`decision-title ${decision.toLowerCase()}`}>
          Patch {decision === 'ACCEPT' ? 'Accepted' : 'Rejected'}
        </div>
        <div className="decision-sub">
          {decision === 'ACCEPT'
            ? 'The secure patch has been approved. The CLI pipeline has been unblocked and the remediated code is ready for deployment review.'
            : 'The patch has been rejected for manual remediation. The vulnerability remains flagged in the security queue.'}
        </div>
        <div style={{ marginTop: '0.5rem', fontSize: '13px', color: 'var(--text-muted)' }}>
          This tab can now be closed.
        </div>
      </div>
      <Footer time={now} />
    </div>
  );

  /* ── main view ── */
  const score   = data.trust_score ?? 0;
  const summary = data.finding_summary ?? '';
  const parts   = summary.match(/^([^|]+)\|?(.*)$/) || [];
  const vulnType = parts[1]?.trim() || summary;
  const file     = data.file      ?? 'unknown';
  const line     = data.line      ?? '?';
  const sev      = severityClass(data.severity ?? 'CRITICAL');

  return (
    <div className="app-shell">
      {/* ─── Topbar ─── */}
      <Topbar score={score} status="review" />

      <div className="content">

        {/* ─── Pipeline crumb ─── */}
        <div className="pipeline-steps">
          <PipeStep label="Ingress" state="done" />
          <span className="pipe-arrow">›</span>
          <PipeStep label="Scan + Consensus" state="done" />
          <span className="pipe-arrow">›</span>
          <PipeStep label="Red Team" state="done" />
          <span className="pipe-arrow">›</span>
          <PipeStep label="Blue Team" state="done" />
          <span className="pipe-arrow">›</span>
          <PipeStep label="HITL Review" state="active" />
        </div>

        {/* ─── Metrics row ─── */}
        <div className="finding-row">
          <div className="finding-stat">
            <div className="finding-stat-label">Severity</div>
            <div className={`finding-stat-value ${sev === 'CRITICAL' ? 'red' : sev === 'HIGH' ? 'amber' : 'cyan'}`}>
              {sev}
            </div>
          </div>
          <div className="finding-stat">
            <div className="finding-stat-label">File</div>
            <div className="finding-stat-value cyan" style={{ fontSize: '13px', fontWeight: 700, wordBreak: 'break-all' }}>
              {file}
            </div>
          </div>
          <div className="finding-stat">
            <div className="finding-stat-label">Line</div>
            <div className="finding-stat-value cyan">:{line}</div>
          </div>
          <div className="finding-stat">
            <div className="finding-stat-label">Trust Score</div>
            <div className={`finding-stat-value ${trustClass(score)}`}>{score}</div>
          </div>
        </div>

        {/* ─── Finding summary card ─── */}
        <div className="card">
          <div className="card-header">
            <div className="card-title">
              <span>🔍</span> Vulnerability Finding
            </div>
            <div className="sev-right">
              <span className={`sev ${sev}`}>{sev}</span>
            </div>
          </div>
          <div className="card-body">
            <div style={{ fontSize: '15px', fontWeight: 700, marginBottom: '6px' }}>{vulnType}</div>
            <div style={{ color: 'var(--text-secondary)', fontSize: '13px' }}>
              OWASP vulnerability detected in AI-generated code. Automated Red Team proof-of-concept exploit was successfully generated. Blue Team patch has been synthesized and is ready for your review below.
            </div>
          </div>
        </div>

        {/* ─── Code diff ─── */}
        <div className="card">
          <div className="card-header">
            <div className="card-title"><span>⚡</span> Code Diff — Original vs Patched</div>
          </div>
          <div className="card-body" style={{ padding: '1rem' }}>
            <div className="diff-grid">
              <div className="diff-pane vuln">
                <div className="diff-pane-header">
                  <span>✗</span> Vulnerable (Original)
                </div>
                <CodeBlock code={data.original_code} highlightMode="vuln" />
              </div>
              <div className="diff-pane patch">
                <div className="diff-pane-header">
                  <span>✓</span> Secure (Patched)
                </div>
                <CodeBlock code={data.patched_code} highlightMode="patch" />
              </div>
            </div>
          </div>
        </div>

        {/* ─── Exploit panel ─── */}
        <div className="card">
          <div className="card-header">
            <div className="card-title"><span>☠</span> Red Team Exploit</div>
            <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>CONFIDENTIAL — For review only</span>
          </div>
          <div className="card-body">
            <button className="exploit-toggle" onClick={() => setExploit(!exploitOpen)}>
              <span>{exploitOpen ? '▲ Hide Proof-of-Concept Exploit' : '▼ Reveal PoC Exploit Script'}</span>
              <span style={{ fontSize: '10px', background: 'var(--accent-red-dim)', padding: '2px 8px', borderRadius: '9999px', border: '1px solid var(--accent-red)' }}>
                RESTRICTED
              </span>
            </button>

            {exploitOpen && (
              <div className="exploit-panel" style={{ marginTop: '12px' }}>
                <div className="exploit-panel-header">
                  <span>☠</span> Red Team Proof-of-Concept — Generated by Claude
                </div>
                <pre>{data.exploit_code}</pre>
              </div>
            )}
          </div>
        </div>

        {/* ─── Action buttons ─── */}
        <div className="card" style={{ borderColor: 'rgba(88,217,249,0.15)' }}>
          <div className="card-header">
            <div className="card-title"><span>🧑‍⚖️</span> Human-in-the-Loop Decision</div>
            <span style={{ fontSize: '11px', color: 'var(--accent-amber)' }}>Pipeline paused — awaiting your approval</span>
          </div>
          <div className="card-body">
            <div style={{ color: 'var(--text-secondary)', fontSize: '13px', marginBottom: '1.25rem' }}>
              Review the two-pane diff above. If the patched code safely eliminates the vulnerability without breaking functionality, click <b style={{ color: 'var(--accent-green)' }}>Accept</b>. Otherwise click <b style={{ color: 'var(--accent-red)' }}>Reject</b> to flag for manual remediation.
            </div>
            <div className="action-row">
              <button
                className="btn btn-reject"
                onClick={() => handleDecision('REJECT')}
                disabled={deciding}
              >
                {deciding ? '…' : '✗'} Reject Patch
              </button>
              <button
                className="btn btn-accept"
                onClick={() => handleDecision('ACCEPT')}
                disabled={deciding}
              >
                {deciding ? '…' : '✓'} Accept Patch
              </button>
            </div>
          </div>
        </div>

      </div>
      <Footer time={now} />
    </div>
  );
}

/* ── sub-components ── */
function Topbar({ score, status }) {
  const tc = score != null ? trustClass(score) : 'amber';
  return (
    <header className="topbar">
      <div className="topbar-brand">
        <div className="topbar-logo">Z</div>
        <div>
          <div className="topbar-name">Zenith</div>
          <div className="topbar-subtitle">Security Review Dashboard</div>
        </div>
      </div>
      <div className="topbar-right">
        <div className="status-pill">
          <span className={`blink ${status === 'review' ? '' : 'ready'}`} />
          {status === 'review' ? 'Awaiting decision' : status === 'done' ? 'Completed' : status}
        </div>
        {score != null && (
          <div className={`trust-badge ${tc}`}>
            <span>Trust</span>
            <span className="score">{score}</span>
            <span>{trustLabel(score)}</span>
          </div>
        )}
      </div>
    </header>
  );
}

function Footer({ time }) {
  return (
    <footer className="footer">
      <span>Zenith · AI-driven Security Scanner · Hackathon Edition</span>
      <span>Generated {time}</span>
    </footer>
  );
}
