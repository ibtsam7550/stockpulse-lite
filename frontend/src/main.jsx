import { useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { ResponsiveContainer, BarChart, Bar, LineChart, Line, AreaChart, Area, PieChart, Pie, Cell, XAxis, YAxis, Tooltip, CartesianGrid } from 'recharts'
import './style.css'

const API = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '')
async function call(path, opt) {
  const r = await fetch(API + path, opt); const j = await r.json().catch(() => null)
  if (!j) throw new Error('The server did not return data. It may be waking up: wait a minute and reload.')
  if (!r.ok) throw new Error(j.detail?.toString() || 'Request failed'); return j
}
function useApi(path) {
  const [s, set] = useState({})
  useEffect(() => {
    let live = true; set({}); if (!path) return
    call(path).then(d => live && set({ d })).catch(e => live && set({ e: e.message }))
    return () => { live = false }
  }, [path])
  return s
}
const Wait = ({ s }) => s.e ? <p className="err">{s.e}</p> : <p>Loading… (a free server can take about a minute to wake)</p>
const COLORS = ['#2563EB', '#D97706', '#0E7490', '#7C3AED', '#DC2626', '#059669']

function Chart({ data, type = 'Bar' }) {
  const tip = <Tooltip contentStyle={{ background: '#fff', border: '1px solid #DCE5EE' }}  />
  const axes = [<CartesianGrid key="g" stroke="#E2E8F0" />, <XAxis key="x" dataKey="label" stroke="#475569" tickFormatter={v => String(v).slice(0, 12)} />, <YAxis key="y" stroke="#475569" width={70} tickFormatter={v => Intl.NumberFormat('en', { notation: 'compact' }).format(v)} />]
  const C = { Bar: BarChart, Line: LineChart, Area: AreaChart }[type]
  const S = { Bar: <Bar dataKey="value" fill="#0E7490" />, Line: <Line dataKey="value" stroke="#D97706" strokeWidth={2} />, Area: <Area dataKey="value" stroke="#0E7490" fill="#0E749033" /> }[type]
  return <ResponsiveContainer width="100%" height={320}>{type === 'Pie'
    ? <PieChart><Pie data={data} dataKey="value" nameKey="label" outerRadius={120}>{data.map((_, i) => <Cell key={i} fill={COLORS[i % 6]} />)}</Pie>{tip}</PieChart>
    : <C data={data}>{axes}{tip}{S}</C>}</ResponsiveContainer>
}
function Table({ rows, onSort }) {
  if (!rows.length) return <p>No rows.</p>
  return <table><thead><tr>{Object.keys(rows[0]).map(k => <th key={k} onClick={() => onSort?.(k)}>{k}</th>)}</tr></thead>
    <tbody>{rows.map((r, i) => <tr key={i}>{Object.values(r).map((v, j) => <td key={j}>{typeof v === 'number' ? v.toLocaleString() : v}</td>)}</tr>)}</tbody></table>
}
const Select = ({ value, set, options, all }) => <select value={value} onChange={e => set(e.target.value)}>
  {all && <option value="">{all}</option>}{options.map(o => <option key={o}>{o}</option>)}</select>

const Box = ({ title, children }) => <div className="panel">{title && <h3>{title}</h3>}{children}</div>
const Metrics = ({ items }) => <div className="kpis">{items.map(([n, v]) => <div className="card" key={n}>{n.replaceAll('_', ' ')}<b>{typeof v === 'number' ? v.toLocaleString() : v}</b></div>)}</div>
const Tabs = ({ names, value, set }) => <div className="tabs">{names.map(n => <button key={n} className={n === value ? 'on' : ''} onClick={() => set(n)}>{n}</button>)}</div>
const pct = v => (v * 100).toFixed(2) + '%'
const Figures = () => { const s = useApi('/api/insights'), [i, set] = useState(0)
  if (!s.d) return <Wait s={s} />; const f = s.d[i]
  return <Box title="Python charts (Matplotlib + Seaborn)"><select value={i} onChange={e => set(+e.target.value)}>{s.d.map((x, k) => <option key={k} value={k}>{k + 1}. {x.title}</option>)}</select>
    <p><img src={API + f.img} alt={f.title} /></p><small>How to read: {f.finding}</small></Box> }

const STEPS = ['Load', 'Explore', 'Clean', 'EDA & Charts', 'Split Data', 'Train Models', 'Evaluate', 'Predict']
function Home({ qs }) {
  const k = useApi(`/api/kpis?${qs}`), e = useApi('/api/explore'), c = useApi(`/api/chart?name=monthly_revenue&${qs}`), f = useApi('/api/insights')
  return <><p>Explore retail data, visualise patterns, train models and predict product sales.</p>
    {k.d ? <Metrics items={Object.entries(k.d)} /> : <Wait s={k} />}
    <Box title="Key findings (all data)">{f.d ? <ul>{f.d.slice(0, 12).filter((_, i) => [0, 3, 5, 10, 11].includes(i)).map(x => <li key={x.img}><b>{x.title}:</b> {x.finding}</li>)}</ul> : <Wait s={f} />}</Box>
    <Box title="The data science workflow"><div className="flow">{STEPS.map((x, i) => <div key={x}><span>{i + 1}</span> {x}</div>)}</div></Box>
    <Box title="Sample records">{e.d ? <Table rows={e.d.head} /> : <Wait s={e} />}</Box>
    <Box title="Column descriptions"><ul><li><b>Invoice</b>: one order</li><li><b>Month, Weekday, Hour</b>: when it was placed</li><li><b>Country, Customer</b>: who bought</li><li><b>revenue</b>: quantity × price (GBP)</li><li><b>units</b>: items in the order</li></ul></Box>
    <Box title="Monthly revenue">{c.d ? <Chart data={c.d.data} type="Line" /> : <Wait s={c} />}</Box></>
}
function Explorer({ qs }) {
  const s = useApi('/api/explore'), [tab, set] = useState('Search & Filter')
  return <><Tabs names={['Search & Filter', 'First & Last Rows', 'Structure', 'Statistics']} value={tab} set={set} />
    {tab === 'Search & Filter' ? <Explore qs={qs} /> : !s.d ? <Wait s={s} /> : <Box>
      {tab === 'First & Last Rows' && <><h3>First 5</h3><Table rows={s.d.head} /><h3>Last 5</h3><Table rows={s.d.tail} /></>}
      {tab === 'Structure' && <><Metrics items={[['rows', s.d.rows], ['columns', s.d.cols]]} /><Table rows={s.d.structure} /></>}
      {tab === 'Statistics' && <Table rows={s.d.describe} />}</Box>}</>
}
function Cleaning() {
  const s = useApi('/api/cleaning'); if (!s.d) return <Wait s={s} />
  const d = s.d, removed = Object.entries(d).filter(([k]) => k.startsWith('removed_'))
  return <><Metrics items={[['raw_rows', d.raw_rows], ['clean_rows', d.clean_rows], ['rows_removed', d.raw_rows - d.clean_rows]]} />
    <Box title="1. Missing values in the raw file"><Table rows={Object.entries(d.missing || {}).map(([column, missing]) => ({ column, missing }))} /><small>A missing Customer ID row is still a real sale, so it is kept for revenue.</small></Box>
    <Box title="2. Rows removed, in order"><Chart data={removed.map(([k, v]) => ({ label: k.slice(8), value: v }))} /><Table rows={removed.map(([k, v]) => ({ rule: k.slice(8), rows: v }))} /></Box>
    <Box title="3. New columns"><p>Revenue = Quantity × Price. Month, Weekday and Hour come from InvoiceDate.</p></Box>
    <Box title="4. Features (X) and target (y)"><p>X: past sales of a product (1, 2, 3, 6 and 12 months back, averages, season). y: next month revenue (regression) or sale yes/no (classification).</p></Box></>
}
function Eda() {
  const s = useApi('/api/eda'); if (!s.d) return <Wait s={s} />
  return <><Box title="Numerical statistics"><Table rows={s.d.stats} /></Box><Box title="Correlation matrix (-1 to +1)"><Table rows={s.d.corr} /><small>Correlation shows association, not causation.</small></Box></>
}
const Visuals = ({ qs }) => <><Charts qs={qs} /><Figures /></>
function Learning() {
  const r = useApi('/api/models'), c = useApi('/api/classify'); if (!r.d || !c.d) return <Wait s={r.d ? c : r} />
  return <><Box title="Two supervised tasks"><p><b>Regression</b> predicts a number: next month revenue. <b>Classification</b> predicts a category: will the product sell, yes or no.</p></Box>
    <Box title="Chronological split"><Metrics items={[['training_rows', c.d.train_rows], ['testing_rows', c.d.test_rows], ['test_months', r.d.test_months.join(', ')]]} /><small>Train on the past, test on later months. A random split would leak the future.</small></Box>
    <Box title="Models"><Table rows={[...Object.keys(r.d.test).slice(1).map(m => ({ task: 'Regression', model: m })), ...Object.keys(c.d.test).slice(1).map(m => ({ task: 'Classification', model: m }))]} /></Box></>
}
function Evaluation() {
  const c = useApi('/api/classify'), r = useApi('/api/models'), [tab, set] = useState('Classification'), [m, setM] = useState('')
  const info = tab === 'Classification' ? c.d : r.d, name = info && (info.test[m] ? m : info.best)
  const a = useApi(tab === 'Regression' && name ? `/api/actual?model=${encodeURIComponent(name)}` : '')
  if (!info) return <Wait s={tab === 'Classification' ? c : r} />
  const t = info.test[name]
  return <><Tabs names={['Classification', 'Regression']} value={tab} set={x => { set(x); setM('') }} />
    <Select value={name} set={setM} options={Object.keys(info.test)} />
    {tab === 'Classification' ? <><Metrics items={['accuracy', 'precision', 'recall', 'f1'].map(k => [k, pct(t[k])])} />
      <Box title="Classification report"><Table rows={t.report} /></Box>
      <Box title="Confusion matrix"><Table rows={['No sale', 'Sale'].map((n, i) => ({ actual: n, 'predicted no sale': t.matrix[i][0], 'predicted sale': t.matrix[i][1] }))} /><small>Correct answers are where actual and predicted match.</small></Box></>
      : <><Metrics items={Object.entries(t)} />{a.d ? <Box title="Actual vs predicted (15 biggest products)"><Table rows={a.d.sample} /><p>{a.d.within_100}% of all test predictions are within £100.</p></Box> : <Wait s={a} />}</>}</>
}
function Comparison() {
  const c = useApi('/api/classify'), r = useApi('/api/models'); if (!c.d || !r.d) return <Wait s={c.d ? r : c} />
  const bars = (title, obj, k, scale = 1) => <Box title={title}><Chart data={Object.entries(obj).map(([label, v]) => ({ label, value: +(v[k] * scale).toFixed(2) }))} /></Box>
  return <><h3>Classification (higher is better) · best on validation: {c.d.best}</h3>
    <Box><Table rows={Object.entries(c.d.test).map(([model, v]) => ({ model, accuracy: pct(v.accuracy), precision: pct(v.precision), recall: pct(v.recall), f1: pct(v.f1) }))} /></Box>
    {bars('Accuracy %', c.d.test, 'accuracy', 100)}{bars('F1-score %', c.d.test, 'f1', 100)}
    <h3>Regression · best on validation: {r.d.best}</h3><Box><Table rows={Object.entries(r.d.test).map(([model, v]) => ({ model, ...v }))} /></Box>
    {bars('MAE £ (lower is better)', r.d.test, 'MAE')}{bars('RMSE £ (lower is better)', r.d.test, 'RMSE')}</>
}
function Predictions() {
  const [tab, set] = useState('Revenue'), [q, setQ] = useState(''), [code, setCode] = useState('')
  const list = useApi(`/api/forecastable?q=${encodeURIComponent(q)}`), chosen = code || list.d?.[0]?.code
  const info = useApi('/api/models'), [model, setModel] = useState('')
  const p = useApi(chosen && tab === 'Revenue' ? `/api/predict?code=${chosen}&model=${encodeURIComponent(model)}` : '')
  const s = useApi(chosen && tab !== 'Revenue' ? `/api/sell?code=${chosen}` : '')
  return <><Tabs names={['Revenue', 'Will it sell?']} value={tab} set={set} /><Box title="Choose a product"><div className="row">
    <input placeholder="search a product" value={q} onChange={e => { setQ(e.target.value); setCode('') }} />
    <select value={chosen || ''} onChange={e => setCode(e.target.value)}>{list.d?.map(x => <option key={x.code} value={x.code}>{x.code} · {x.name}</option>)}</select>
    {tab === 'Revenue' && info.d && <Select value={model || info.d.best} set={setModel} options={Object.keys(info.d.test).slice(1)} />}</div></Box>
    {tab !== 'Revenue' ? <Box title="All classification models">{s.d ? <Table rows={s.d} /> : <Wait s={s} />}</Box>
      : p.d ? <Box title={`Forecast for ${p.d.month}`}><Metrics items={[['prediction £', p.d.prediction], ['low £', p.d.low], ['high £', p.d.high], ['naive guess £', p.d.naive]]} /><small>Range: 80th percentile of validation errors for products of a similar size. It covered {p.d.coverage}% of the test cases, so treat it as a guide. Naive guess = last month again. The forecast month is only partly recorded in the data. Below: the last 12 months.</small><Chart data={p.d.history} type="Area" /></Box> : <Wait s={p} />}
    {tab === 'Revenue' && info.d && <Box title="Model evaluation and limitations"><Table rows={Object.entries(info.d.test).map(([model, v]) => ({ model, ...v }))} />
      <ul><li>Uses past sales only; no price, promotion, stock or marketing data.</li><li>Sudden seasonal spikes and new products are hard to predict.</li><li>The range is a typical error, not a guarantee.</li></ul></Box>}</>
}
function Charts({ qs }) {
  const [name, setName] = useState('monthly_revenue'), [type, setType] = useState('Bar')
  const k = useApi(`/api/kpis?${qs}`), c = useApi(`/api/chart?name=${name}&${qs}`)
  return <>
    {k.d ? <div className="kpis">{Object.entries(k.d).map(([n, v]) => <div className="panel" key={n}>{n.replaceAll('_', ' ')}<b>{v.toLocaleString()}</b></div>)}</div> : <Wait s={k} />}
    <div className="panel"><div className="row">
      <Select value={name} set={setName} options={['monthly_revenue', 'monthly_orders', 'avg_order_value', 'top_products', 'low_products', 'countries', 'weekday', 'hour', 'repeat_customers']} />
      <Select value={type} set={setType} options={['Bar', 'Line', 'Area', 'Pie']} /></div>
      {c.d ? <><Chart data={c.d.data} type={type} /><p><small>How it works: {c.d.how}</small></p><details><summary>View data</summary><Table rows={c.d.data} /></details></> : <Wait s={c} />}
    </div></>
}
function Explore({ qs }) {
  const [view, setView] = useState('products'), [q, setQ] = useState(''), [sort, setSort] = useState('revenue'), [desc, setDesc] = useState(true)
  const s = useApi(`/api/${view}?${qs}&q=${encodeURIComponent(q)}&sort=${sort}&desc=${desc}`)
  return <div className="panel"><div className="row">
    <Select value={view} set={setView} options={['products', 'orders', 'watchlist']} />
    <input placeholder="search product name / invoice" value={q} onChange={e => setQ(e.target.value)} />
    <a className="btn" href={`${API}/api/export?${qs}`}>Export CSV</a></div>
    {s.d ? <Table rows={s.d} onSort={k => { setDesc(k === sort ? !desc : true); setSort(k) }} /> : <Wait s={s} />}
    <small>Top 50 rows. Click a heading to sort. Watchlist = no sales in the last 3 months (country filter only).</small></div>
}
function Report({ qs }) {
  const country = new URLSearchParams(qs).get('country') || '', p = `country=${encodeURIComponent(country)}`
  const s = useApi(`/api/report?${p}`), meta = useApi('/api/meta'); if (!s.d) return <Wait s={s} />
  return <><Box title="Evidence-backed findings"><ul>{s.d.findings.map(f => <li key={f}>{f}</li>)}</ul>
      <div className="row"><a className="btn" href={`${API}/api/report/export?${p}`}>Download full report (CSV)</a><a className="btn" href={`${API}/api/watchlist/export?${p}`}>Download watchlist (CSV)</a></div>
      <small>Grade A = top products giving about 80% of revenue, B = next 15%, C = the rest. Year-on-year compares the latest 3 complete months with the same months a year before. No cost data, so no profit.</small></Box>
    <Box title="ABC grades"><Table rows={s.d.grades} />{s.d.grades.length > 0 && <Chart data={s.d.grades.map(g => ({ label: 'Grade ' + g.grade, value: g.revenue }))} />}</Box>
    <Box title="Important products that are declining (grade A, down 30% or more)"><Table rows={s.d.declining} /></Box>
    <Box title="Low-performing watchlist (no sales in the last 3 months)"><Table rows={s.d.watchlist} /></Box></>
}
function Assistant() {
  const [q, setQ] = useState('Which products generated the most revenue this quarter?'), [s, set] = useState({})
  const ask = () => { set({ busy: true }); call('/api/chat', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ question: q }) }).then(d => set({ d })).catch(e => set({ e: e.message })) }
  return <div className="panel"><h3>AI knowledge assistant</h3><div className="row"><input value={q} onChange={e => setQ(e.target.value)} onKeyDown={e => e.key === 'Enter' && ask()} /><button onClick={ask} disabled={s.busy}>ASK ▶</button></div>
    {s.busy && <p>Thinking…</p>}{s.e && <p className="err">{s.e}</p>}
    {s.d && <>{s.d.note && <p className="err">{s.d.note}</p>}<small>Workflow: {s.d.steps.join(' → ')}</small><p style={{ whiteSpace: 'pre-wrap' }}>{s.d.answer}</p>{s.d.data && <><h3>Calculated from data</h3><pre>{s.d.data}</pre></>}<h3>Sources</h3>{!s.d.sources.length && <p>No supporting document found.</p>}{s.d.sources.map((x, i) => <p key={i}><b>[{x.file}]</b> <small>{x.text}…</small> {x.url && <a href={x.url} target="_blank" rel="noreferrer">source</a>}</p>)}</>}</div>
}
const TERMS = [['Feature', 'an input the model uses'], ['Target', 'the answer it learns to predict'], ['EDA', 'studying data with summaries and charts'], ['Lag', 'sales from an earlier month'], ['Accuracy', 'share of correct yes/no answers'], ['Precision', 'of predicted sales, how many happened'], ['Recall', 'of real sales, how many were found'], ['F1', 'balance of precision and recall'], ['MAE', 'average error in pounds'], ['RMSE', 'error that punishes big misses'], ['R2', 'share of variation explained'], ['RAG', 'find relevant text first, then answer from it'], ['FAISS', 'finds texts with similar meaning']]
const FIELDS = [['Invoice', 'order number; starts with C if cancelled'], ['StockCode', 'product code'], ['Description', 'product name'], ['Quantity', 'items on the line'], ['InvoiceDate', 'date and time of sale'], ['Price', 'unit price in GBP'], ['Customer ID', 'buyer, sometimes missing'], ['Country', 'buyer country'], ['Revenue', 'derived: Quantity × Price']]
const About = () => <><Box title="About this project"><p>Data: Online Retail II (Kaggle). Tools: Pandas, NumPy, Matplotlib, Seaborn, scikit-learn, LangChain, FAISS, Gemini, FastAPI, React, Recharts, Docker, Render.</p><p>Source: <a href="https://www.kaggle.com/datasets/mashlyn/online-retail-ii-uci">Kaggle: Online Retail II UCI</a>. Original: <a href="https://archive.ics.uci.edu/dataset/502/online+retail+ii">UCI Machine Learning Repository</a>, Chen, D. (2012), licence CC BY 4.0.</p><p>Limits: no cost or stock data, so no profit figures.</p><p>Muhammad Ibtsam ul Haq (MSDSF26M008) · Rimsha Mukhtiar (MSDSF26M002) · Tools and Techniques in Data Science · Dr. Muhammad Nadeem Majeed</p></Box>
  <Box title="Cleaning choices"><ul><li>Remove exact duplicate rows.</li><li>Remove cancelled invoices (returns), so revenue is gross sales.</li><li>Remove quantity or price of zero or less, and non-product codes such as postage.</li><li>Remove extreme rows: quantity over 10,000 or unit price over £1,000.</li><li>Keep rows without a customer ID for revenue; leave them out of customer analysis.</li></ul></Box>
  <Box title="Data dictionary"><Table rows={FIELDS.map(([field, meaning]) => ({ field, meaning }))} /></Box>
  <Box title="Features and model approach"><ul><li>Features for a month use only earlier months: sales 1, 2, 3, 6 and 12 months back, 3 and 6 month averages, median, maximum, spread, active months, units, store trend and season.</li><li>Chronological split: train on the past, choose the model on 3 validation months, report on the next 3 test months.</li><li>Every model is compared with a naive baseline.</li></ul></Box>
  <Box title="Limitations"><ul><li>Data ends in December 2011; the last month is partial.</li><li>No category, cost, profit, stock or promotion fields.</li><li>One UK-based retailer, so results may not apply to other shops.</li><li>Large seasonal spikes are hard to forecast.</li></ul></Box>
  <Box title="Learning guide"><Table rows={TERMS.map(([term, meaning]) => ({ term, meaning }))} /></Box></>

const PAGES = { 'Home Dashboard': Home, 'Dataset Explorer': Explorer, 'Data Cleaning': Cleaning, 'Exploratory Analysis': Eda, 'Data Visualization': Visuals, 'Product Report': Report,
  'Machine Learning': Learning, 'Model Evaluation': Evaluation, 'Model Comparison': Comparison, 'Predictions': Predictions, 'AI Assistant': Assistant, 'About & Guide': About }
function App() {
  const [page, setPage] = useState('Home Dashboard'), [start, setStart] = useState(''), [end, setEnd] = useState(''), [country, setCountry] = useState('')
  const meta = useApi('/api/meta'), Page = PAGES[page]
  const qs = new URLSearchParams({ start, end, country }).toString()
  return <div className="app"><aside><h2>StockPulse</h2><small>Data Science & Machine Learning</small>
    <nav>{Object.keys(PAGES).map(p => <button key={p} className={p === page ? 'on' : ''} onClick={() => setPage(p)}>{p}</button>)}</nav></aside>
    <main><h1>{page === 'Home Dashboard' ? 'Retail Sales Data Science Dashboard' : page}</h1>
      {meta.d ? (page === 'Home Dashboard' || page === 'Dataset Explorer' || page === 'Data Visualization' || page === 'Product Report') && <div className="row">
        {page !== 'Product Report' && <><Select value={start} set={setStart} options={meta.d.months} all="From: start" /><Select value={end} set={setEnd} options={meta.d.months} all="To: end" /></>}
        <Select value={country} set={setCountry} options={meta.d.countries} all="All countries" /></div> : <Wait s={meta} />}
      <Page qs={qs} /></main></div>
}
createRoot(document.getElementById('root')).render(<App />)
