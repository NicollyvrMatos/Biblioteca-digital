import { useEffect, useMemo, useState } from "react";
import { Routes, Route, Link, useParams, useNavigate } from "react-router-dom";
import {
  Search, BookOpen, GraduationCap, FileText, Eye, Download,
  ArrowLeft, Plus, Trash2, UploadCloud, Library, CalendarDays
} from "lucide-react";
import { getWorks, getWork, createWork, deleteWork } from "./api";

function Header() {
  return (
    <header className="site-header">
      <div className="header-inner">
        <Link to="/" className="brand">
          <span className="brand-mark"><Library size={22} /></span>
          <span>Biblioteca <strong>Digital</strong></span>
        </Link>
        <nav><Link to="/">Acervo</Link><Link to="/admin">Área administrativa</Link></nav>
      </div>
    </header>
  );
}

function Footer() {
  return <footer className="footer"><div className="container footer-inner">
    <span>Biblioteca Digital</span><span>Acervo de Trabalhos de Conclusão de Curso</span>
  </div></footer>;
}

function WorkCard({ work }) {
  return <article className="work-card">
    <div className="work-icon"><FileText size={22} /></div>
    <div className="work-main">
      <div className="work-year">{work.ano}</div>
      <h2>{work.titulo}</h2>
      <div className="work-meta">
        <span><strong>Autor:</strong> {work.autor}</span>
        <span><strong>Orientador:</strong> {work.orientador}</span>
        {work.coordenadores && <span><strong>Coordenador(es):</strong> {work.coordenadores}</span>}
      </div>
    </div>
    <div className="card-actions">
      <Link className="button button-primary" to={`/trabalho/${work.id}`}><Eye size={17} /> Visualizar</Link>
    </div>
  </article>;
}

function Home() {
  const [works, setWorks] = useState([]);
  const [query, setQuery] = useState("");
  const [year, setYear] = useState("Todos");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    getWorks().then(setWorks).catch(e => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  const years = useMemo(() => ["Todos", ...new Set(works.map(w => String(w.ano))).values()]
    .sort((a, b) => a === "Todos" ? -1 : Number(b) - Number(a)), [works]);

  const filtered = works.filter(w => {
    const text = [w.titulo, w.autor, w.orientador, w.coordenadores].join(" ").toLowerCase();
    return (year === "Todos" || String(w.ano) === year) && text.includes(query.toLowerCase().trim());
  });

  return <>
    <section className="hero">
      <div className="container hero-content">
        <div className="eyebrow"><GraduationCap size={16} /> ACERVO ACADÊMICO</div>
        <h1>Conhecimento que<br /><em>conecta</em> gerações.</h1>
        <p>Explore trabalhos acadêmicos, pesquisas e projetos desenvolvidos em nossa instituição.</p>
        <div className="hero-stats"><div><strong>{works.length}</strong><span>trabalhos no acervo</span></div><div><strong>{years.length - 1}</strong><span>anos disponíveis</span></div></div>
      </div>
      <div className="hero-decoration"><BookOpen size={170} strokeWidth={0.7} /></div>
    </section>

    <main className="container library-section">
      <div className="section-heading">
        <div><div className="eyebrow dark"><span className="eyebrow-line"></span> EXPLORE O ACERVO</div><h2>Trabalhos disponíveis</h2></div>
        <span className="result-count">{filtered.length} {filtered.length === 1 ? "trabalho encontrado" : "trabalhos encontrados"}</span>
      </div>

      <div className="filters">
        <label className="search-box"><Search size={19} /><input value={query} onChange={e => setQuery(e.target.value)} placeholder="Buscar por título, autor ou orientador..." /></label>
        <div className="year-filters" aria-label="Filtrar por ano">
          {years.map(y => <button key={y} className={year === y ? "year-chip active" : "year-chip"} onClick={() => setYear(y)}>{y}</button>)}
        </div>
      </div>

      {loading && <div className="state-message">Carregando trabalhos...</div>}
      {error && <div className="state-message error">{error}<br />Verifique se a API Python está em execução.</div>}
      {!loading && !error && filtered.length > 0 && <div className="work-list">{filtered.map(w => <WorkCard key={w.id} work={w} />)}</div>}
      {!loading && !error && filtered.length === 0 && <div className="empty-state"><BookOpen size={32} /><h3>Nenhum trabalho encontrado</h3><p>Tente outro termo de busca ou escolha outro ano.</p></div>}
    </main>
  </>;
}

function WorkDetails() {
  const { id } = useParams();
  const [work, setWork] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => { getWork(id).then(setWork).catch(e => setError(e.message)); }, [id]);

  if (error) return <main className="container detail-wrap"><Link className="back-link" to="/"><ArrowLeft size={17}/> Voltar ao acervo</Link><div className="state-message error">{error}</div></main>;
  if (!work) return <main className="container detail-wrap"><div className="state-message">Carregando trabalho...</div></main>;

  return <main className="container detail-wrap">
    <Link className="back-link" to="/"><ArrowLeft size={17}/> Voltar ao acervo</Link>
    <div className="detail-heading"><div className="eyebrow dark">BIBLIOTECA DIGITAL / TRABALHO</div><h1>{work.titulo}</h1>
      <div className="detail-meta"><span><strong>Autor</strong>{work.autor}</span><span><strong>Orientador</strong>{work.orientador}</span><span><strong>Ano</strong>{work.ano}</span></div>
    </div>
    <section className="viewer-panel">
      <div className="viewer-top"><div><FileText size={18}/><strong>Visualização do documento</strong></div>
        {work.arquivo_url && <a className="button button-primary" href={work.arquivo_url} target="_blank" rel="noreferrer" download><Download size={17}/> Baixar TCC</a>}
      </div>
      {work.arquivo_url ? <iframe className="pdf-frame" title={`Visualização de ${work.titulo}`} src={`${work.arquivo_url}#toolbar=1&navpanes=0`} /> :
        <div className="no-file"><FileText size={38}/><h3>Documento ainda não disponível</h3><p>O cadastro deste trabalho não possui um PDF anexado.</p></div>}
    </section>
    <div className="detail-extra"><span><CalendarDays size={16}/> Publicado em {work.ano}</span>{work.coordenadores && <span>Coordenador(es): {work.coordenadores}</span>}</div>
  </main>;
}

function Admin() {
  const [works, setWorks] = useState([]);
  const [token, setToken] = useState("");
  const [form, setForm] = useState({ titulo:"", autor:"", orientador:"", coordenadores:"", ano:String(new Date().getFullYear()) });
  const [file, setFile] = useState(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const refresh = () => getWorks().then(setWorks).catch(e => setError(e.message));
  useEffect(() => { refresh(); }, []);
  const change = e => setForm({ ...form, [e.target.name]: e.target.value });

  async function submit(e) {
    e.preventDefault(); setBusy(true); setMessage(""); setError("");
    try {
      const data = new FormData();
      Object.entries(form).forEach(([key, value]) => data.append(key, value));
      if (file) data.append("arquivo", file);
      await createWork(data, token);
      setMessage("Trabalho cadastrado com sucesso.");
      setForm({ titulo:"", autor:"", orientador:"", coordenadores:"", ano:String(new Date().getFullYear()) });
      setFile(null); e.target.reset(); refresh();
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  async function remove(id) {
    if (!confirm("Deseja realmente excluir este trabalho?")) return;
    try { await deleteWork(id, token); refresh(); setMessage("Trabalho excluído."); }
    catch (err) { setError(err.message); }
  }

  return <main className="container admin-wrap">
    <div className="section-heading"><div><div className="eyebrow dark">GERENCIAMENTO</div><h1>Área administrativa</h1><p className="muted">Cadastre e gerencie os trabalhos do acervo.</p></div></div>
    <section className="admin-card">
      <h2><Plus size={19}/> Novo trabalho</h2>
      <p className="muted">Informe os dados e anexe o arquivo PDF do TCC.</p>
      <form onSubmit={submit} className="admin-form">
        <label className="field full">Token administrativo<input value={token} onChange={e => setToken(e.target.value)} type="password" required placeholder="Token configurado no servidor"/></label>
        <label className="field full">Título do trabalho<input name="titulo" value={form.titulo} onChange={change} required /></label>
        <label className="field">Autor<input name="autor" value={form.autor} onChange={change} required /></label>
        <label className="field">Orientador<input name="orientador" value={form.orientador} onChange={change} required /></label>
        <label className="field">Coordenador(es)<input name="coordenadores" value={form.coordenadores} onChange={change} placeholder="Separe os nomes por vírgula"/></label>
        <label className="field">Ano<input name="ano" type="number" min="1900" max="2100" value={form.ano} onChange={change} required /></label>
        <label className="field full upload-field"><span>Arquivo PDF</span><div className="upload-area"><UploadCloud size={25}/><input type="file" accept="application/pdf,.pdf" onChange={e => setFile(e.target.files?.[0] || null)}/><small>{file ? file.name : "Selecione o PDF do trabalho (opcional)"}</small></div></label>
        {error && <p className="notice error full">{error}</p>}{message && <p className="notice success full">{message}</p>}
        <div className="form-actions full"><button className="button button-primary" disabled={busy}>{busy ? "Salvando..." : "Salvar trabalho"}</button></div>
      </form>
    </section>
    <section className="admin-card">
      <h2><Library size={19}/> Trabalhos cadastrados ({works.length})</h2>
      <div className="admin-list">{works.map(w => <div className="admin-row" key={w.id}><div><strong>{w.titulo}</strong><small>{w.autor} · {w.ano}</small></div><button className="icon-button danger-text" onClick={() => remove(w.id)} title="Excluir"><Trash2 size={18}/></button></div>)}</div>
    </section>
  </main>;
}

export default function App() {
  return <><Header/><Routes><Route path="/" element={<Home/>}/><Route path="/trabalho/:id" element={<WorkDetails/>}/><Route path="/admin" element={<Admin/>}/></Routes><Footer/></>;
}
