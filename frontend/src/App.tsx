import { useEffect, useState, useCallback } from "react";
import { j, post, patch, fileUrl, waitJob } from "./api";

type View = { name: "home" } | { name: "new" } | { name: "artists" } | { name: "project"; id: string };

export default function App() {
  const [v, setV] = useState<View>({ name: "home" });
  return (
    <>
      <header>
        <h1>4E MUSIC STUDIO</h1>
        <button onClick={() => setV({ name: "home" })}>Stüdyo</button>
        <button onClick={() => setV({ name: "artists" })}>Sanatçılar</button>
      </header>
      <main>
        {v.name === "home" && <Home go={setV} />}
        {v.name === "new" && <NewClip go={setV} />}
        {v.name === "artists" && <Artists />}
        {v.name === "project" && <Project id={v.id} />}
      </main>
    </>
  );
}

function Home({ go }: { go: (v: View) => void }) {
  const [ps, setPs] = useState<any[]>([]);
  const [h, setH] = useState<any>(null);
  useEffect(() => { j("/api/projects").then(setPs); j("/api/health").then(setH).catch(() => {}); }, []);
  return (
    <>
      <button className="big" onClick={() => go({ name: "new" })}>＋ YENİ KLİP OLUŞTUR</button>
      <h3>Servis durumu</h3>
      <div className="grid">
        {h?.providers.map((p: any) => (
          <div className="card" key={p.name}>
            <b>{p.name}</b> {p.paid ? <span className="tag">ücretli</span> : <span className="tag">ücretsiz</span>}{" "}
            <span className={p.available ? "ok" : "bad"}>{p.available ? "hazır" : "kullanılamaz"}</span>
            <div className="mut">{p.capabilities.join(", ") || "yetenek yok"}</div>
            {p.reason && <small className="bad">{p.reason}</small>}
            {p.notes.map((n: string) => <div className="warn" key={n}>{n}</div>)}
            <small>doğrulama: {p.verified}</small>
          </div>
        ))}
        {h && <div className="card"><b>YouTube</b> <span className={h.youtube[0] ? "ok" : "bad"}>{h.youtube[0] ? "yapılandırıldı" : "yapılandırılmadı"}</span><div><small>{h.youtube[1]}</small></div></div>}
      </div>
      <h3>Projeler</h3>
      {ps.map((p) => (
        <div className="card row" key={p.id} style={{ cursor: "pointer" }} onClick={() => go({ name: "project", id: p.id })}>
          <b>{p.title}</b><span className="tag">{p.artist}</span>
          {Object.entries(p.steps).map(([k, s]) => <span className="tag" key={k}>{k}: {String(s)}</span>)}
        </div>
      ))}
    </>
  );
}

function NewClip({ go }: { go: (v: View) => void }) {
  const [artists, setArtists] = useState<any>({});
  const [err, setErr] = useState("");
  useEffect(() => { j("/api/artists").then(setArtists); }, []);
  const submit = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const r = await fetch("/api/projects", { method: "POST", body: new FormData(e.currentTarget) });
    if (!r.ok) return setErr((await r.json()).detail);
    go({ name: "project", id: (await r.json()).id });
  };
  return (
    <form className="card" onSubmit={submit}>
      <h3>Yeni klip</h3>
      <label>Şarkı dosyası (WAV, MP3, M4A, FLAC)</label><input type="file" name="audio" accept=".wav,.mp3,.m4a,.flac" required />
      <label>Şarkı adı</label><input name="title" required />
      <label>Sanatçı</label>
      <select name="artist">{Object.values(artists).map((a: any) => <option key={a.id} value={a.id}>{a.name} — {a.role}</option>)}</select>
      <label>Müzik türü</label><input name="genre" />
      <label>Şarkı sözleri (boş bırakırsanız analizde otomatik transkripsiyon isteyebilirsiniz)</label><textarea name="lyrics" rows={8} />
      <label>İstenen klip tarzı</label><input name="style" placeholder="ör. sinematik, neon, yağmurlu" />
      <label>Klip süresi</label><input name="duration" placeholder="Boş = şarkının tamamı" />
      <label>Özel yönetmen notları</label><textarea name="notes" rows={3} />
      {err && <div className="bad">{err}</div>}
      <p><button className="p">Yükle ve projeyi aç</button></p>
    </form>
  );
}

function Artists() {
  const [a, setA] = useState<any>({});
  const load = () => j("/api/artists").then(setA);
  useEffect(() => { load(); }, []);
  const up = async (id: string, f: File | undefined) => {
    if (!f) return;
    const fd = new FormData(); fd.append("file", f);
    await fetch(`/api/artists/${id}/references`, { method: "POST", body: fd }); load();
  };
  return (
    <div className="grid">
      {Object.values(a).map((x: any) => (
        <div className="card" key={x.id}>
          <h3>{x.name} <span className="tag">{x.role}</span></h3>
          <div>{x.age} · {x.hair}</div><div>{x.outfit}</div>
          <small>{x.distinguishing}</small>
          <p>Referanslar: {x.references.length ? x.references.join(", ") : <span className="bad">yok — yer tutucu kullanılır</span>}</p>
          <input type="file" accept="image/*" onChange={(e) => up(x.id, e.target.files?.[0])} />
        </div>
      ))}
    </div>
  );
}

function Project({ id }: { id: string }) {
  const [p, setP] = useState<any>(null);
  const [job, setJob] = useState<any>(null);
  const [msg, setMsg] = useState("");
  const load = useCallback(() => j(`/api/projects/${id}`).then(setP), [id]);
  useEffect(() => { load(); }, [load]);

  const run = async (url: string, body?: unknown) => {
    setMsg("");
    try {
      const { job: jid } = await post(url, body);
      const done = await waitJob(jid, (x) => { setJob(x); });
      if (done.status === "error") setMsg(done.message);
    } catch (e: any) { setMsg(e.message); }
    setJob(null); load();
  };
  if (!p) return <div>Yükleniyor…</div>;
  const a = p.analysis;
  const prov = ["local-motion", "replicate", "none"];
  return (
    <>
      <h2>{p.title} <span className="tag">{p.artist}</span></h2>
      {job && (
        <div className="card"><b>{job.kind}</b> — {job.message}<div className="bar"><div style={{ width: `${job.percent}%` }} /></div><small>%{job.percent}</small></div>
      )}
      {msg && <div className="card bad">{msg}</div>}

      <div className="card">
        <div className="row">
          <button className="b" onClick={() => run(`/api/projects/${id}/analyze`, { transcribe: !p.lyrics })}>1 · Analiz et</button>
          <button className="b" onClick={() => run(`/api/projects/${id}/storyboard`)}>2 · Senaryo + Storyboard</button>
          <button className="b" onClick={() => run(`/api/projects/${id}/scenes/generate`)}>3 · Sahneleri üret</button>
          <button className="b" onClick={() => run(`/api/projects/${id}/render`)}>4 · Render (3 çıktı)</button>
          <button className="b" onClick={() => run(`/api/projects/${id}/youtube/prepare`)}>5 · YouTube paketi</button>
          <button className="p" onClick={() => run(`/api/projects/${id}/run-all`, { transcribe: !p.lyrics })}>▶ Hepsini çalıştır</button>
        </div>
        <div className="row" style={{ marginTop: 10 }}>
          {(["image_provider", "video_provider", "lipsync_provider"] as const).map((k) => (
            <label key={k} style={{ margin: 0 }}>{k}
              <select value={p.settings[k]} onChange={(e) => patch(`/api/projects/${id}/settings`, { [k]: e.target.value }).then(load)}>
                {prov.map((x) => <option key={x}>{x}</option>)}
              </select></label>
          ))}
        </div>
        <div>{Object.entries(p.steps).map(([k, s]) => <span className="tag" key={k} style={{ marginRight: 6 }}>{k}: {String(s)}</span>)}</div>
      </div>

      <div className="card">
        <b>Maliyet</b> — toplam {p.costs.total_usd} USD · onaylı bütçe: {JSON.stringify(p.costs.approved)}
        <div className="row" style={{ marginTop: 8 }}>
          <Approve id={id} kind="replicate" onDone={load} />
          <Approve id={id} kind="anthropic" onDone={load} />
        </div>
        <small>Ücretli sağlayıcılar onaylı bütçe olmadan çağrılmaz.</small>
      </div>

      {a && (
        <div className="card">
          <b>Analiz</b> — {a.duration}s · {a.bpm} BPM · {a.sections.length} bölüm
          <div className="row">{a.sections.map((s: any, i: number) => <span className="tag" key={i}>{s.label} {s.start}–{s.end}s</span>)}</div>
          {a.confidence_notes.map((n: string) => <div className="warn" key={n}>{n}</div>)}
        </div>
      )}
      {p.treatment && <div className="card"><b>Senaryo</b> <span className="tag">{p.treatment.mode}</span><p>{p.treatment.story}</p></div>}

      {p.storyboard.length > 0 && <h3>Storyboard ({p.storyboard.length} sahne)</h3>}
      <div className="grid">
        {p.storyboard.map((s: any) => <Scene key={s.n} pid={id} s={s} run={run} reload={load} />)}
      </div>

      {Object.keys(p.outputs).length > 0 && (
        <div className="card"><b>Çıktılar</b>
          <div className="grid">
            {(["youtube", "shorts", "promo"] as const).filter((k) => p.outputs[k]).map((k) => (
              <div key={k}><div>{k}</div><video controls src={fileUrl(id, p.outputs[k])} /></div>))}
          </div>
          {p.render_stats && <small>Son render: {p.render_stats.rendered} sahne yeniden render, {p.render_stats.cached} önbellekten.</small>}
        </div>
      )}

      {p.youtube && (
        <div className="card"><b>YouTube yayın merkezi</b>
          <p><b>{p.youtube.meta.title}</b></p>
          <pre style={{ whiteSpace: "pre-wrap" }}>{p.youtube.meta.description}</pre>
          <div className="row">{p.youtube.meta.tags.map((t: string) => <span className="tag" key={t}>{t}</span>)}</div>
          <img style={{ maxWidth: 360, borderRadius: 8, marginTop: 8 }} src={fileUrl(id, p.youtube.thumbnail)} />
          {p.youtube.meta.suggestions.map((x: string) => <div className="warn" key={x}>{x}</div>)}
          {p.youtube.published ? <p className="ok">Yüklendi: {p.youtube.published.url} ({p.youtube.published.privacy})</p> : (
            <div className="row">
              <button className="b" onClick={async () => { await post(`/api/projects/${id}/youtube/approve`, { privacy: "private" }); load(); }}>Yayını onayla (gizli yükle)</button>
              <button className="p" disabled={!p.youtube.approved} onClick={() => run(`/api/projects/${id}/youtube/publish`)}>YouTube'a yükle</button>
              <small>{p.youtube.approved ? "Onaylandı" : "Onaylamadan yayınlanmaz"}</small>
            </div>)}
        </div>
      )}

      {p.errors.length > 0 && (
        <div className="card"><b className="bad">Hata günlüğü</b>
          {p.errors.map((e: any) => <div key={e.id}><small>{e.where_}: {e.message}</small></div>)}</div>
      )}
    </>
  );
}

function Approve({ id, kind, onDone }: { id: string; kind: string; onDone: () => void }) {
  const [v, setV] = useState("1");
  return (
    <span className="row">
      <input style={{ width: 70 }} value={v} onChange={(e) => setV(e.target.value)} />
      <button className="b" onClick={async () => { await post(`/api/projects/${id}/approvals`, { kind, budget_usd: parseFloat(v) }); onDone(); }}>
        {kind} için {v} USD onayla</button>
    </span>
  );
}

function Scene({ pid, s, run, reload }: { pid: string; s: any; run: (u: string, b?: unknown) => Promise<void>; reload: () => void }) {
  const fx = s.effects;
  const set = (k: string, val: unknown) => patch(`/api/projects/${pid}/scenes/${s.n}`, { effects: { [k]: val } }).then(reload);
  return (
    <div className="card">
      <b>#{s.n}</b> <span className="tag">{s.section}</span> <small>{s.start}–{s.end}s</small>
      {s.assets.clip ? <video controls src={fileUrl(pid, s.assets.clip)} /> : <div className="mut" style={{ padding: 30 }}>klip yok</div>}
      <div><small>{s.location} · {s.camera_angle} / {s.camera_motion}</small></div>
      <div><small>{s.expression} · {s.character_motion}</small></div>
      {s.lyric && <div>♪ {s.lyric}</div>}
      <div><small>dudak senk.: <span className={s.status.lipsync === "done" ? "ok" : "bad"}>{s.status.lipsync}</span></small></div>
      {s.error && <div className="bad"><small>{s.error}</small></div>}
      <details><summary>Promptlar</summary><small>{s.image_prompt}</small><hr /><small>{s.video_prompt}</small></details>
      <details><summary>Montaj efektleri</summary>
        <label>Renk</label><select value={fx.grade} onChange={(e) => set("grade", e.target.value)}>{["none", "warm", "cool", "noir", "neon", "film"].map((g) => <option key={g}>{g}</option>)}</select>
        <label>Geçiş</label><select value={fx.transition} onChange={(e) => set("transition", e.target.value)}>{["cut", "fade", "flash"].map((g) => <option key={g}>{g}</option>)}</select>
        <label>Zoom {fx.zoom}</label><input type="range" min="1" max="1.6" step="0.05" value={fx.zoom} onChange={(e) => set("zoom", +e.target.value)} />
        <label>Blur {fx.blur}</label><input type="range" min="0" max="10" step="1" value={fx.blur} onChange={(e) => set("blur", +e.target.value)} />
        <label>Film grain {fx.grain}</label><input type="range" min="0" max="1" step="0.1" value={fx.grain} onChange={(e) => set("grain", +e.target.value)} />
        <label>Hız {fx.speed}</label><input type="range" min="0.5" max="2" step="0.25" value={fx.speed} onChange={(e) => set("speed", +e.target.value)} />
        <label><input type="checkbox" style={{ width: "auto" }} checked={!!fx.particles} onChange={(e) => set("particles", e.target.checked)} /> Parçacık efekti</label>
      </details>
      <div className="row" style={{ marginTop: 8 }}>
        <button className="b" onClick={() => run(`/api/projects/${pid}/scenes/${s.n}/regenerate`)}>↻ Bu sahneyi yeniden üret</button>
      </div>
    </div>
  );
}
