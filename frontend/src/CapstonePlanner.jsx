// Capstone Planner page: runs the Python algorithms in backend/capstone (sorting, knapsack DP,
// Dijkstra, nearest-neighbour TSP) and shows each phase's output plus runtime charts.
import React, { useState, useEffect } from 'react';
import { LineChart, Line, XAxis, YAxis, Tooltip, Legend, CartesianGrid, ResponsiveContainer } from 'recharts';
import { Play, Upload, Timer, CheckCircle2 } from 'lucide-react';
import { api, send } from './services/api';

const COLORS = ['#45d4f4', '#ffbf69', '#9b8aff', '#52dbad', '#ff8277'];
const CHARTS = [
  { key: 'sorting', title: 'Phase 2a · Sorting parcels', xLabel: 'parcels', log: true,
    note: 'Merge sort scales as O(n log n); insertion sort as O(n²). Python’s built-in sort is C code, so it is faster than any pure-Python version.' },
  { key: 'knapsack', title: 'Phase 2b · Knapsack DP vs greedy', xLabel: 'parcels', log: false,
    note: 'DP is O(n·W) and always optimal; greedy is far faster but can miss the best set.' },
  { key: 'dijkstra', title: 'Phase 3a · Dijkstra (one source)', xLabel: 'road nodes', log: false,
    note: 'Heap-based Dijkstra grows as O((V+E) log V).' },
  { key: 'tsp', title: 'Phase 3b · Stop ordering', xLabel: 'stops', log: true,
    note: 'Nearest neighbour is O(k²). 2-opt gives shorter tours but costs much more time.' },
  { key: 'pipeline', title: 'Phase 4 · Whole planner, per step', xLabel: 'parcels', log: true,
    note: 'Where the time goes when the full pipeline runs. Dijkstra and knapsack dominate; sorting and TSP are cheap.' },
];

function Pipeline({ t }) {
  const steps = [
    ['1', 'Merge sort', 'O(n log n)', 'sort'],
    ['2', 'Knapsack DP', 'O(n·W)', 'knapsack'],
    ['3', 'Dijkstra', 'O((V+E) log V)', 'dijkstra'],
    ['4', 'Nearest-neighbour TSP', 'O(k²)', 'tsp'],
  ];
  return (
    <div className="cap-steps">
      {steps.map(([n, name, big, k]) => (
        <div className="cap-step" key={k}>
          <span className="cap-step-num">{n}</span>
          <b>{name}</b>
          <small>{big}</small>
          {t && <em><Timer size={12} /> {t[k]} ms</em>}
        </div>
      ))}
    </div>
  );
}

function RouteMap({ graph, result }) {
  const pos = Object.fromEntries(graph.nodes.map(n => [n.id, n]));
  const used = new Set();
  result.road_path.forEach((a, i) => { const b = result.road_path[i + 1]; if (b !== undefined) used.add(Math.min(a, b) + '-' + Math.max(a, b)); });
  const order = Object.fromEntries(result.tour.map((n, i) => [n, i]));
  const showLabels = graph.nodes.length <= 60;
  return (
    <svg viewBox="-6 -6 112 112" className="cap-map" role="img" aria-label="Delivery route on the road graph">
      {graph.edges.map((e, i) => {
        const on = used.has(Math.min(e.u, e.v) + '-' + Math.max(e.u, e.v));
        return <line key={i} x1={pos[e.u].x} y1={pos[e.u].y} x2={pos[e.v].x} y2={pos[e.v].y} stroke={on ? '#45d4f4' : '#2a4558'} strokeWidth={on ? 1.1 : 0.3} />;
      })}
      {graph.nodes.map(n => {
        const isDepot = n.id === result.depot, isStop = n.id in order && !isDepot;
        return (
          <g key={n.id}>
            <circle cx={n.x} cy={n.y} r={isDepot ? 3.2 : isStop ? 2.6 : 1.1} fill={isDepot ? '#ffbf69' : isStop ? '#9b8aff' : '#52687a'} />
            {(isStop || isDepot) && <text x={n.x} y={n.y + 0.9} fontSize="2.6" textAnchor="middle" fill="#07111b" fontWeight="700">{n.id}</text>}
            {isStop && <text x={n.x + 3.2} y={n.y - 2.2} fontSize="2.3" fill="#ffbf69" fontWeight="700">#{order[n.id]}</text>}
            {showLabels && !isStop && !isDepot && <text x={n.x + 1.8} y={n.y - 1.2} fontSize="2.2" fill="#6f879a">{n.id}</text>}
          </g>
        );
      })}
    </svg>
  );
}

function DpTable({ result }) {
  const { table } = result.knapsack;
  if (!table) return <p className="cap-note">The DP table is only shown for small problems (it has {'(n+1) × (W+1)'} cells).</p>;
  const sorted = result.sorted_parcels;
  const picked = new Set(result.knapsack.selected.map(p => p.id));
  return (
    <div className="table-wrap cap-dp">
      <table>
        <thead><tr><th>parcel \ capacity</th>{table[0].map((_, w) => <th key={w}>{w}</th>)}</tr></thead>
        <tbody>
          {table.map((row, i) => (
            <tr key={i} className={i && picked.has(sorted[i - 1].id) ? 'picked' : ''}>
              <th>{i === 0 ? '(none)' : `${sorted[i - 1].id} (${sorted[i - 1].weight}kg, v${sorted[i - 1].value})`}</th>
              {row.map((v, w) => <td key={w} className={i === table.length - 1 && w === row.length - 1 ? 'answer' : ''}>{v}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function BenchChart({ spec, data }) {
  const rows = data.sizes.map((s, i) => ({ size: s, ...Object.fromEntries(Object.entries(data.series).map(([k, v]) => [k, v[i]])) }));
  return (
    <div className="panel cap-chart">
      <div className="section-kicker">{spec.title}</div>
      <ResponsiveContainer width="100%" height={250}>
        <LineChart data={rows} margin={{ top: 8, right: 12, left: 0, bottom: 22 }}>
          <CartesianGrid stroke="#203847" strokeDasharray="3 3" />
          <XAxis dataKey="size" stroke="#8fa6b8" fontSize={12} label={{ value: spec.xLabel, position: 'insideBottom', offset: -8, fill: '#8fa6b8', fontSize: 12 }} />
          <YAxis stroke="#8fa6b8" fontSize={12} scale={spec.log ? 'log' : 'auto'} domain={spec.log ? ['auto', 'auto'] : [0, 'auto']} allowDataOverflow />
          <Tooltip contentStyle={{ background: '#0c1a27', border: '1px solid #203847' }} formatter={v => (v == null ? '—' : v + ' ms')} />
          <Legend wrapperStyle={{ paddingTop: 12 }} />
          {Object.keys(data.series).map((k, i) => <Line key={k} type="monotone" dataKey={k} stroke={COLORS[i % COLORS.length]} strokeWidth={2} dot connectNulls />)}
        </LineChart>
      </ResponsiveContainer>
      <p className="cap-note">{spec.note}</p>
      {spec.key === 'tsp' && <p className="cap-note">Nearest-neighbour length ÷ optimal (brute force): {Object.entries(data.optimal_ratio).map(([k, v]) => `${k} stops: ${v}`).join(' · ')}</p>}
    </div>
  );
}

export default function CapstonePlanner() {
  const [mode, setMode] = useState('sample');
  const [form, setForm] = useState({ parcels: 200, nodes: 60, capacity: 50, seed: 1 })  // capacity default follows the mode (50 sample, 100 generated);
  const [improve, setImprove] = useState(false);
  const [custom, setCustom] = useState(null);
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [bench, setBench] = useState(null);
  const [benchBusy, setBenchBusy] = useState(false);
  const set = k => e => setForm(f => ({ ...f, [k]: e.target.value }));

  const run = async () => {
    setBusy(true); setError('');
    try {
      const body = mode === 'custom' ? { mode, dataset: custom, improve } : { mode, improve, ...Object.fromEntries(Object.entries(form).map(([k, v]) => [k, Number(v)])) };
      setResult(await api('/capstone/plan', send('POST', body)));
    } catch (e) { setError(e.message); } finally { setBusy(false); }
  };
  const runBench = async () => {
    setBenchBusy(true); setError('');
    try { setBench(await api('/capstone/benchmark', send('POST', {}))); } catch (e) { setError(e.message); } finally { setBenchBusy(false); }
  };
  const upload = e => {
    const f = e.target.files[0]; if (!f) return;
    const r = new FileReader();
    r.onload = () => { try { setCustom(JSON.parse(r.result)); setError(''); } catch { setCustom(null); setError('That file is not valid JSON.'); } };
    r.readAsText(f);
  };
  useEffect(() => { run(); }, []);

  const k = result?.knapsack;
  return (
    <>
      <div className="page-heading">
        <div>
          <div className="eyebrow">WORKSPACE / CAPSTONE</div>
          <h1>Capstone Planner</h1>
          <p>Prioritise parcels, fill the van, and build the shortest delivery route using algorithms written from scratch in Python.</p>
        </div>
      </div>

      <section className="panel cap-controls">
        <div className="section-kicker">DATASET</div>
        <div className="cap-modes" role="tablist">
          {[['sample', 'Bundled sample'], ['generate', 'Generate random'], ['custom', 'Upload JSON']].map(([m, label]) => (
            <button key={m} role="tab" aria-selected={mode === m} className={mode === m ? 'active' : ''} onClick={() => { setMode(m); setForm(f => ({ ...f, capacity: m === 'sample' ? 50 : m === 'generate' ? 100 : f.capacity })); }}>{label}</button>
          ))}
        </div>
        <div className="cap-form">
          {mode === 'generate' && [['parcels', 'Parcels (1–2000)'], ['nodes', 'Road nodes (2–500)'], ['capacity', 'Van capacity kg'], ['seed', 'Random seed']].map(([key, label]) => (
            <label className="field" key={key}><span>{label}</span><input type="number" value={form[key]} onChange={set(key)} /></label>
          ))}
          {mode === 'sample' && (
            <label className="field"><span>Van capacity kg</span><input type="number" value={form.capacity} onChange={set('capacity')} /></label>
          )}
          {mode === 'custom' && (
            <label className="field"><span>Dataset file (same format as capstone/data/small.json)</span><input type="file" accept="application/json,.json" onChange={upload} /></label>
          )}
          <label className="check-row"><input type="checkbox" checked={improve} onChange={e => setImprove(e.target.checked)} /><span><b>Improve with 2-opt</b><small>Optional step after nearest neighbour</small></span></label>
          <button className="primary" onClick={run} disabled={busy || (mode === 'custom' && !custom)}><Play size={16} /> {busy ? 'Planning…' : 'Run planner'}</button>
        </div>
        {error && <div className="error" role="alert">{error}</div>}
      </section>

      {result && <>
        <section className="panel cap-section">
          <div className="section-kicker">PIPELINE · {result.parcel_count} PARCELS · TOTAL {result.timings_ms.total} ms</div>
          <Pipeline t={result.timings_ms} />
        </section>

        <section className="panel cap-section">
          <div className="section-kicker">PHASE 2 · SORT, THEN PACK THE VAN</div>
          <div className="cap-summary">
            <div><small>CAPACITY USED</small><b>{k.total_weight} / {result.capacity} kg</b>
              <div className="cap-bar"><i style={{ width: Math.min(100, 100 * k.total_weight / result.capacity) + '%' }} /></div></div>
            <div><small>DP TOTAL VALUE (OPTIMAL)</small><b>{k.total_value}</b></div>
            <div><small>GREEDY VALUE</small><b>{k.greedy_value}</b>{k.total_value > k.greedy_value && <span className="cap-win">DP wins by {k.total_value - k.greedy_value}</span>}</div>
            <div><small>PARCELS LOADED</small><b>{k.selected.length} of {result.parcel_count}</b></div>
          </div>
          <h3>Parcels in priority order (earliest deadline, then highest priority)</h3>
          <div className="table-wrap cap-parcels">
            <table>
              <thead><tr><th>#</th><th>Parcel</th><th>Deadline</th><th>Priority</th><th>Weight</th><th>Value</th><th>Node</th><th>Loaded</th></tr></thead>
              <tbody>
                {result.sorted_parcels.slice(0, 60).map((p, i) => {
                  const on = k.selected.some(s => s.id === p.id);
                  return <tr key={p.id} className={on ? 'picked' : ''}><td>{i + 1}</td><td>{p.id}</td><td>D{p.deadline}</td><td>{p.priority}</td><td>{p.weight} kg</td><td>{p.value}</td><td>{p.destination}</td><td>{on && <CheckCircle2 size={15} />}</td></tr>;
                })}
              </tbody>
            </table>
            {result.sorted_parcels.length > 60 && <p className="cap-note">Showing the first 60 of {result.sorted_parcels.length}.</p>}
          </div>
          <h3>Dynamic-programming table</h3>
          <DpTable result={result} />
        </section>

        <section className="panel cap-section">
          <div className="section-kicker">PHASE 3 · SHORTEST PATHS AND DELIVERY ORDER</div>
          <div className="cap-route">
            <RouteMap graph={result.graph} result={result} />
            <div>
              <div className="cap-summary one">
                <div><small>ROUTE LENGTH</small><b>{result.tour_length} km</b></div>
                <div><small>NEAREST NEIGHBOUR ONLY</small><b>{result.nn_length} km</b></div>
                <div><small>STOPS</small><b>{result.stops.length}</b></div>
              </div>
              <h3>Delivery order</h3>
              <p className="cap-seq">{[...result.tour, result.depot].map((n, i) => <span key={i} className={i === 0 || i === result.tour.length ? 'depot' : ''}>{n}</span>)}</p>
              <h3>Road path (Dijkstra between stops)</h3>
              <p className="cap-seq small">{result.road_path.map((n, i) => <span key={i}>{n}</span>)}</p>
              <p className="cap-note">Numbers inside circles are node IDs · amber = depot · purple = delivery stops, tagged #1, #2… in visit order · blue lines = roads used.</p>
            </div>
          </div>
        </section>
      </>}

      <section className="panel cap-section">
        <div className="panel-title"><div><div className="section-kicker">PHASE 4 · PERFORMANCE TESTING</div><h2>Runtime charts</h2><p>Times each algorithm on growing inputs (about 2–3 seconds).</p></div>
          <button className="secondary" onClick={runBench} disabled={benchBusy}><Timer size={16} /> {benchBusy ? 'Measuring…' : bench ? 'Run again' : 'Run benchmark'}</button></div>
        {bench && <div className="cap-charts">{CHARTS.map(c => <BenchChart key={c.key} spec={c} data={bench[c.key]} />)}</div>}
      </section>
    </>
  );
}
