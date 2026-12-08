import { useState, useMemo } from "react";
import type { FormEvent } from "react";
import {
  AlertCircle, ArrowRight, Check, CheckCircle2, ChevronDown, CircleHelp,
  ClipboardCheck, Copy, FileText, HelpCircle, LayoutDashboard, Loader2,
  LogOut, Menu, MessageSquareText, Plus, Send, Settings, ShieldCheck,
  Sparkles, Upload, WandSparkles, X, Home, CircleHelp as QuestionsIcon,
  ClipboardList, CheckCircle, History, Clock3
} from 'lucide-react'
import { analyseRequest, saveProjectDraft } from './lib/api'
import type { AnalysisResult } from './types'

const example = 'Hey, can you build us a website? Nothing fancy, just something modern that shows our services and lets people contact us. Should be quick, right?'

const demoResult: AnalysisResult = {
  confirmed: [
    { text: 'Build a website', quote: 'can you build us a website?' },
    { text: 'Include a services section', quote: 'shows our services' },
    { text: 'Include a way for visitors to contact the business', quote: 'lets people contact us' }
  ],
  unclear: [
    '“Nothing fancy” — the expected level of design and functionality is not defined.',
    '“Modern” — no visual references, style direction or brand guidelines are provided.',
    '“Quick” — no specific delivery date or timeline is stated.'
  ],
  missing: ['Number of pages', 'Budget or price range', 'Deadline and milestones', 'Revision rounds', 'Who supplies the website content', 'Hosting and domain arrangements'],
  brief: `Project: Business website\n\nObjective: Create a website that presents the business's services and gives visitors a way to contact the business.\n\nConfirmed scope:\n• Website build\n• Services information section\n• Contact method\n\nOpen items to confirm before work begins:\n• Number of pages and required functionality\n• Visual direction and meaning of “modern”\n• Budget, deadline and revision rounds\n• Content ownership, domain and hosting`,
  checklist: ['Confirm page count and sitemap', 'Collect logo, brand assets and website content', 'Agree on visual references and design direction', 'Confirm contact method (form, email or phone)', 'Agree on budget, deadline and revision rounds', 'Confirm domain and hosting responsibility'],
  questions: [
    'How many pages do you need, and what content should each page include?',
    'Could you share 2–3 websites that match the modern style you have in mind?',
    'What is your target launch date and budget range?',
    'How many rounds of revisions should be included?'
  ]
}

function downloadBrief(content: string) {
  const blob = new Blob([content], { type: 'text/plain;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = 'BriefReady-project-brief.txt'
  a.click()
  URL.revokeObjectURL(url)
}

export default function App() {
  const [message, setMessage] = useState('')
  const [result, setResult] = useState<AnalysisResult | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [demo, setDemo] = useState(false)
  const [active, setActive] = useState('Overview')
  const [checked, setChecked] = useState<boolean[]>([])
  const [mobileNav, setMobileNav] = useState(false)
  const [isLoggedIn, setIsLoggedIn] = useState(false)
  const [showLogin, setShowLogin] = useState(false)
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [loginError, setLoginError] = useState('')
  const [savedDrafts, setSavedDrafts] = useState<Array<{ id: string; title: string; message: string; result: AnalysisResult; checked: boolean[]; savedAt: string }>>(() => {
    try { return JSON.parse(localStorage.getItem('briefready-saved-drafts') || '[]') } catch { return [] }
  })
  const [saveNotice, setSaveNotice] = useState('')
  const [approvalStatus, setApprovalStatus] = useState<'In review' | 'Approved'>('In review')
  const [versions, setVersions] = useState<Array<{ id: string; label: string; content: string; createdAt: string }>>([])

  const completion = useMemo(() => result?.checklist.length ? Math.round(checked.filter(Boolean).length / result.checklist.length * 100) : 0, [checked, result])

  async function handleAnalyse() {
    if (!message.trim()) return
    setLoading(true); setError(''); setDemo(false)
    try {
      const data = await analyseRequest(message.trim())
      setResult(data)
      setChecked(data.checklist.map(() => false))
      setActive('Output')
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not connect to the analysis service.')
      setResult(demoResult)
      setChecked(demoResult.checklist.map(() => false))
      setActive('Output')
      setDemo(true)
    } finally { setLoading(false) }
  }

  function copy(text: string) {
    void navigator.clipboard?.writeText(text)
  }

  const briefText = result ? result.brief : ''
  const fullExport = result ? [
    'CLIENT REQUEST', message, '', 'CONFIRMED REQUIREMENTS', ...result.confirmed.map(x => `- ${x.text}\n  Evidence: ${x.quote}`),
    '', 'UNCLEAR STATEMENTS', ...result.unclear.map(x => `- ${x}`), '', 'MISSING INFORMATION', ...result.missing.map(x => `- ${x}`),
    '', 'PROJECT BRIEF', result.brief, '', 'DELIVERABLES CHECKLIST', ...result.checklist.map((x, i) => `${checked[i] ? '[x]' : '[ ]'} ${x}`),
    '', 'CLIENT QUESTIONS', ...result.questions.map((x, i) => `${i + 1}. ${x}`)
  ].join('\n') : ''

  async function saveDraft() {
    if (!result) return
    const draft = { id: `${Date.now()}`, title: (result.brief.split('\n')[0] || 'Untitled brief').slice(0, 70), message, result, checked, savedAt: new Date().toLocaleString() }
    const next = [draft, ...savedDrafts]
    setVersions(old => [{ id: draft.id, label: `Version ${old.length + 1}`, content: result.brief, createdAt: draft.savedAt }, ...old])
    setSavedDrafts(next)
    localStorage.setItem('briefready-saved-drafts', JSON.stringify(next))
    try {
      const saved = await saveProjectDraft(message.trim())
      setSaveNotice(`Draft saved to PostgreSQL (Project #${saved.project_id}).`)
    } catch (e) {
      setSaveNotice(e instanceof Error ? e.message : 'Draft could not be saved to the database.')
    }
  }

  function openDraft(draft: (typeof savedDrafts)[number]) {
    setMessage(draft.message); setResult(draft.result); setChecked(draft.checked); setDemo(false); setActive('Output'); setSaveNotice('')
    document.getElementById('workspace')?.scrollIntoView({ behavior: 'smooth' })
  }

  function handleLogin(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    if (!email.trim() || !password.trim()) {
      setLoginError('Enter both your email and password to continue.')
      return
    }
    // Frontend preview only. Connect this handler to the real authentication API.
    setLoginError('')
    setIsLoggedIn(true)
  }

  const landingPage = (
    <div className="cinema-landing">
      <header className="cinema-nav">
        <div className="cinema-logo"><span className="logo-glyph">B</span> BriefReady</div>
        <nav className="cinema-links">
          <a href="#how-it-works">How it works</a>
          <a href="#features">Features</a>
          <a href="#principle">Our principle</a>
        </nav>
        <div className="cinema-nav-actions">
          <span className="nav-signin">Signed in</span>
          <button className="nav-start" onClick={() => document.getElementById("workspace")?.scrollIntoView({ behavior: "smooth" })}>Continue <ArrowRight size={13} /></button>
        </div>
      </header>

      <main className="cinema-hero">
        <div className="cinema-metric metric-left-top"><strong>3</strong><span>LAYERS OF CLARITY</span></div>
        <div className="cinema-metric metric-left-bottom"><strong>100%</strong><span>QUOTE-GROUNDED FACTS</span></div>
        <div className="cinema-metric metric-right-top"><strong>01</strong><span>CLIENT MESSAGE</span></div>
        <div className="cinema-metric metric-right-bottom"><strong>0</strong><span>SILENT ASSUMPTIONS</span></div>

        <div className="hero-copy">
          <div className="hero-overline"><span /> THE AI BRIEFING ASSISTANT FOR FREELANCERS</div>
          <h1>Make every brief<br /><em>crystal clear.</em></h1>
          <p>Turn vague client requests into clear, evidence-backed project briefs. See what’s confirmed, what’s unclear, and what’s missing — before the work begins.</p>
          <div className="hero-actions">
            <button className="hero-primary" onClick={() => document.getElementById("workspace")?.scrollIntoView({ behavior: "smooth" })}>Continue <ArrowRight size={15} /></button>
            <a href="#how-it-works" className="hero-secondary">Discover how it works <span>↗</span></a>
          </div>
          <div className="hero-caption"><ShieldCheck size={13} /> Your client’s words. Clearly separated from assumptions.</div>
        </div>
        <div className="light-columns" aria-hidden="true"><i /><i /><i /><i /><i /><i /><i /><i /><i /></div>
        <div className="hero-bottom-note">CLARITY BEFORE COMMITMENT <span>·</span> BRIEFREADY AI</div>
      </main>

      <section className="landing-details" id="how-it-works">
        <div className="detail-eyebrow">A BETTER WAY TO START</div>
        <h2>Understand the request.<br /><em>Then start the work.</em></h2>
        <p>BriefReady analyses the client’s original message and keeps facts, ambiguity and missing information separate. It then prepares an editable brief, a deliverables checklist and prioritised questions for your client.</p>
        <p className="how-it-works-extra">Start by pasting the message exactly as your client sent it. BriefReady examines each request, links confirmed requirements to the words that support them, highlights statements that could be interpreted in different ways, and identifies details that have not been provided. You can then review the findings, edit the project brief, track deliverables and use the suggested questions to clarify expectations before work begins.</p>
        <p className="how-it-works-extra">Nothing is silently turned into a fact. The original client wording stays available beside the analysis, so you can check why a requirement was identified and decide what needs follow-up. The goal is to help you agree on scope, deadlines, budget, revisions and deliverables with fewer misunderstandings before you commit to the project.</p>
        <div className="how-it-works-flow">
          <div><span>STEP 01</span><strong>Paste the original message</strong><p>Use an email, chat, or project note without rewriting the client's words.</p></div>
          <div><span>STEP 02</span><strong>Review the analysis</strong><p>See confirmed details, unclear statements and missing information separately.</p></div>
          <div><span>STEP 03</span><strong>Prepare with confidence</strong><p>Refine your brief, checklist and questions before agreeing to the work.</p></div>
        </div>
        <button className="details-continue" onClick={() => document.getElementById("workspace")?.scrollIntoView({ behavior: "smooth" })}>Continue to BriefReady <ArrowRight size={15} /></button>
        <div className="detail-columns" id="features">
          <div><span>01 / CONFIRMED</span><h3>What they actually said</h3><p>Every confirmed requirement is linked to its supporting client quote.</p></div>
          <div><span>02 / UNCLEAR</span><h3>What needs definition</h3><p>Ambiguous wording stays visible instead of being polished into assumptions.</p></div>
          <div><span>03 / MISSING</span><h3>What hasn’t been answered</h3><p>Spot gaps like budget, deadline, revisions and deliverables before kickoff.</p></div>
        </div>
        <div className="principle-strip" id="principle"><ShieldCheck size={18} /> <span><strong>Our rule:</strong> an assumption is never presented as a confirmed fact.</span></div>
      </section>

      <footer className="cinema-footer"><span>© 2026 BRIEFREADY</span><span>MAKE THE VAGUENESS VISIBLE.</span><span>BUILT FOR FREELANCERS & SMALL TEAMS</span></footer>
    </div>
  )

  if (!isLoggedIn) {
    return (
      <div className="signin-screen">
        <div className="signin-topbar">
          <div className="cinema-logo"><span className="logo-glyph">B</span> BriefReady</div>
          <span>PRIVATE WORKSPACE · AI BRIEFING ASSISTANT</span>
        </div>
        <main className="signin-layout">
          <section className="signin-story">
            <div className="signin-app-title">
              <span className="signin-app-glyph">B</span>
              <span>BriefReady</span>
            </div>
            <div className="signin-overline"><span /> BEFORE THE WORK BEGINS</div>
            <h1>Start with<br /><em>clarity.</em></h1>
            <p>BriefReady helps freelancers turn vague client requests into clear, evidence-backed project briefs — separating what was said from what is still uncertain.</p>
            <div className="signin-points">
              <div><span>01</span><p><strong>Ground every requirement</strong><small>Confirmed details stay linked to the client's exact words.</small></p></div>
              <div><span>02</span><p><strong>Make uncertainty visible</strong><small>Ambiguous statements and missing details are never hidden.</small></p></div>
              <div><span>03</span><p><strong>Move forward confidently</strong><small>Prepare an editable brief, checklist and client questions.</small></p></div>
            </div>
            <div className="signin-light" aria-hidden="true"><i /><i /><i /><i /><i /></div>
          </section>
          <section className="signin-form-panel">
            <div className="signin-form-mark"><WandSparkles size={20} /></div>
            <div className="signin-form-kicker">WELCOME TO BRIEFREADY</div>
            <h2>Sign in</h2>
            <p>Enter your credentials to continue to your workspace.</p>
            <form onSubmit={handleLogin}>
              <label htmlFor="login-email">Email address</label>
              <input id="login-email" type="email" autoComplete="username" placeholder="you@company.com" value={email} onChange={e => setEmail(e.target.value)} required />
              <label htmlFor="login-password">Password</label>
              <input id="login-password" type="password" autoComplete="current-password" placeholder="Enter your password" value={password} onChange={e => setPassword(e.target.value)} required />
              {loginError && <div className="login-error"><AlertCircle size={15} />{loginError}</div>}
              <button className="signin-submit" type="submit">Continue to BriefReady <ArrowRight size={16} /></button>
            </form>
            <div className="signin-security"><ShieldCheck size={14} /> Your client requests should stay private.</div>
            <div className="signin-preview-note">Preview mode: any non-empty email and password opens the homepage. Connect your FastAPI/JWT authentication endpoint for real accounts.</div>
          </section>
        </main>
        <footer className="signin-footer"><span>© 2026 BRIEFREADY</span><span>CLARITY BEFORE COMMITMENT</span></footer>
      </div>
    )
  }

  return (
    <>
      {landingPage}
      <div id="workspace" className="workspace-section">
        <div className="app-shell">
          <aside className={`sidebar ${mobileNav ? 'sidebar-open' : ''}`}>
            <div className="brand"><div className="brand-mark"><WandSparkles size={19} /></div><span>Brief<span className="brand-light">Ready</span></span><button className="mobile-close" onClick={() => setMobileNav(false)}><X size={18} /></button></div>
            <div className="workspace-label">WORKSPACE</div>
            <nav>
              <button className={`nav-item ${active === 'Overview' ? 'selected' : ''}`} onClick={() => { setActive('Overview'); setMobileNav(false) }}><Home size={18} /> Overview</button>
              <button className={`nav-item ${active === 'New Brief' ? 'selected' : ''}`} onClick={() => { setActive('New Brief'); setMobileNav(false) }}><Plus size={18} /> New Brief</button>
              <button className={`nav-item ${active === 'My Briefs' ? 'selected' : ''}`} onClick={() => { setActive('My Briefs'); setMobileNav(false) }}><FileText size={18} /> My Briefs <span className="nav-count">{savedDrafts.length}</span></button>
              <button className={`nav-item ${active === 'Client Questions' ? 'selected' : ''}`} onClick={() => { setActive('Client Questions'); setMobileNav(false) }}><QuestionsIcon size={18} /> Client Questions</button>
              <button className={`nav-item ${active === 'Deliverables' ? 'selected' : ''}`} onClick={() => { setActive('Deliverables'); setMobileNav(false) }}><ClipboardList size={18} /> Deliverables</button>
              <button className={`nav-item ${active === 'Review & Approval' ? 'selected' : ''}`} onClick={() => { setActive('Review & Approval'); setMobileNav(false) }}><CheckCircle size={18} /> Review &amp; Approval</button>
              <button className={`nav-item ${active === 'Version History' ? 'selected' : ''}`} onClick={() => { setActive('Version History'); setMobileNav(false) }}><History size={18} /> Version History</button>
            </nav>
            <div className="sidebar-bottom">
              <div className="help-card"><div className="help-icon"><CircleHelp size={17} /></div><strong>Need a hand?</strong><p>Learn how to turn a client message into a clear brief.</p><button onClick={() => setMessage(example)}>Try an example <ArrowRight size={14} /></button></div>
              <button className={`nav-item ${active === 'Settings' ? 'selected' : ''}`} onClick={() => { setActive('Settings'); setMobileNav(false) }}><Settings size={18} /> Settings</button><button className="nav-item" onClick={() => { setIsLoggedIn(false); setPassword(""); setShowLogin(false) }}><LogOut size={18} /> Sign out</button>
              <div className="profile"><div className="avatar">TR</div><div><strong>Team workspace</strong><small>Free plan</small></div><ChevronDown size={16} /></div>
            </div>
          </aside>

          <main className="main-area">
            <header className="topbar">
              <button className="mobile-menu" onClick={() => setMobileNav(true)}><Menu size={20} /></button>
              <div className="breadcrumb">Workspace <span>/</span> <b>{active}</b></div>
              <div className="top-actions"><span className="secure"><ShieldCheck size={15} /> Private workspace</span><div className="top-avatar">TR</div></div>
            </header>

            <div className="content">
              {active === 'Overview' && <section className="settings-page">
                <div className="eyebrow"><Home size={14} /> WORKSPACE HOME</div><h1>Welcome to your workspace</h1><p className="settings-intro">Turn client requests into clear briefs, track deliverables and keep every decision organised.</p>
                <div className="summary-grid">
                  <div className="summary-card"><div className="summary-icon"><FileText size={18} /></div><div><strong>{savedDrafts.length}</strong><span>My briefs</span></div></div>
                  <div className="summary-card"><div className="summary-icon"><ClipboardList size={18} /></div><div><strong>{result?.checklist.length ?? 0}</strong><span>Deliverables</span></div></div>
                  <div className="summary-card"><div className="summary-icon"><QuestionsIcon size={18} /></div><div><strong>{result?.questions.length ?? 0}</strong><span>Client questions</span></div></div>
                </div>
                <div className="settings-card"><div className="settings-card-heading"><div><h2>Get started</h2><p>Create a brief from a client message or continue with a saved one.</p></div></div><div className="result-actions"><button className="primary-button" onClick={() => setActive('New Brief')}>Create new brief <ArrowRight size={15} /></button><button className="secondary-button" onClick={() => setActive('My Briefs')}>View my briefs</button></div></div>
                {savedDrafts.slice(0, 3).map(d => <article className="saved-draft-card" key={d.id}><div><h2>{d.title}</h2><p>Saved {d.savedAt}</p><small>{d.message.slice(0, 120)}</small></div><button className="secondary-button" onClick={() => openDraft(d)}>Open <ArrowRight size={14} /></button></article>)}
              </section>}

              {active === 'New Brief' && <>
                <section className="welcome"><div><div className="eyebrow"><Sparkles size={14} /> YOUR AI BRIEFING ASSISTANT</div><h1>Make every brief <span>crystal clear.</span></h1><p>Paste the client's original message. BriefReady separates confirmed requirements, unclear statements and missing details.</p></div><div className="welcome-art"><div className="art-card art-back"><span className="art-line long" /><span className="art-line" /><span className="art-line short" /></div><div className="art-card art-front"><div className="art-check"><Check size={17} /></div><span className="art-line long" /><span className="art-line" /><span className="art-line short" /><div className="art-tag">Brief ready</div></div></div></section>
                <section className="input-panel"><div className="panel-heading"><div className="step-number">01</div><div><h2>Paste the client's request</h2><p>Start with the message exactly as you received it. Don't clean it up.</p></div><span className="input-chip"><MessageSquareText size={14} /> Raw input</span></div><textarea value={message} onChange={e => setMessage(e.target.value)} placeholder="Paste a WhatsApp message, email, or client note here..." /><div className="input-footer"><button className="text-button" onClick={() => setMessage(example)}><Sparkles size={15} /> Use sample request</button><span>{message.length} characters</span><button className="primary-button" disabled={!message.trim() || loading} onClick={handleAnalyse}>{loading ? <><Loader2 className="spin" size={17} /> Analysing...</> : <>Generate Brief <ArrowRight size={17} /></>}</button></div>{error && <div className="error-note"><AlertCircle size={16} /><span>{error} {demo && 'Showing sample analysis so you can preview the interface.'}</span></div>}</section>
              </>}

              {active === 'My Briefs' && <section className="saved-briefs-page"><div className="eyebrow"><FileText size={14} /> YOUR WORKSPACE</div><h1>My Briefs</h1><p className="settings-intro">Drafts saved in this browser. Reopen one to continue editing.</p>{savedDrafts.length ? <div className="saved-drafts-list">{savedDrafts.map(d => <article className="saved-draft-card" key={d.id}><div><h2>{d.title}</h2><p>Saved {d.savedAt}</p><small>{d.message.slice(0, 150)}{d.message.length > 150 ? '…' : ''}</small></div><button className="secondary-button" onClick={() => openDraft(d)}>Open brief <ArrowRight size={14} /></button></article>)}</div> : <div className="saved-empty"><FileText size={25} /><h2>No saved briefs yet</h2><p>Analyse a client request, then choose Save draft.</p><button className="primary-button" onClick={() => setActive('New Brief')}>Create a brief <ArrowRight size={15} /></button></div>}</section>}

              {active === 'Client Questions' && <section className="settings-page"><div className="eyebrow"><QuestionsIcon size={14} /> CLIENT COMMUNICATION</div><h1>Client Questions</h1><p className="settings-intro">Clarify open points before confirming the project scope.</p>{result?.questions.length ? result.questions.map((q, i) => <article className="saved-draft-card" key={i}><div><h2>Question {i + 1}</h2><p>{q}</p></div><button className="secondary-button" onClick={() => copy(q)}><Copy size={14} /> Copy</button></article>) : <div className="saved-empty"><h2>No questions yet</h2><p>Generate a brief to create prioritised questions for your client.</p><button className="primary-button" onClick={() => setActive('New Brief')}>Create a brief</button></div>}</section>}

              {active === 'Deliverables' && <section className="settings-page"><div className="eyebrow"><ClipboardList size={14} /> PROJECT TRACKING</div><h1>Deliverables</h1><p className="settings-intro">Track the work required to complete the current brief.</p>{result ? <><div className="progress-row"><span>{checked.filter(Boolean).length} of {result.checklist.length} completed</span><strong>{completion}%</strong></div><div className="progress-track"><div style={{ width: `${completion}%` }} /></div><div className="settings-card">{result.checklist.map((item, i) => <label className={`check-row ${checked[i] ? 'is-checked' : ''}`} key={i}><input type="checkbox" checked={!!checked[i]} onChange={e => setChecked(old => old.map((v, n) => n === i ? e.target.checked : v))} /><span className="custom-check"><Check size={12} /></span><span>{item}</span></label>)}</div></> : <div className="saved-empty"><h2>No deliverables yet</h2><p>Generate a brief to create its deliverables checklist.</p><button className="primary-button" onClick={() => setActive('New Brief')}>Create a brief</button></div>}</section>}

              {active === 'Review & Approval' && <section className="settings-page"><div className="eyebrow"><CheckCircle size={14} /> FINAL REVIEW</div><h1>Review &amp; Approval</h1><p className="settings-intro">Review the current brief before marking it ready for approval.</p><div className="settings-card"><h2>Review status: {approvalStatus}</h2><p>{result ? 'A brief is available for review.' : 'Generate a brief before starting review.'}</p>{result && <><textarea className="brief-editor" readOnly value={result.brief} /><div className="result-actions"><button className="secondary-button" onClick={() => setApprovalStatus('In review')}>Keep in review</button><button className="primary-button" onClick={() => setApprovalStatus('Approved')}>Mark approved <Check size={14} /></button></div></>}</div></section>}

              {active === 'Version History' && <section className="settings-page"><div className="eyebrow"><History size={14} /> CHANGE TRACKING</div><h1>Version History</h1><p className="settings-intro">Snapshots are created whenever you save a draft in this browser.</p>{versions.length ? versions.map(v => <article className="saved-draft-card" key={v.id}><div><h2>{v.label}</h2><p><Clock3 size={12} /> {v.createdAt}</p><small>{v.content.slice(0, 160)}</small></div><button className="secondary-button" onClick={() => { if (result) setResult({ ...result, brief: v.content }); setActive('Output') }}>Restore version</button></article>) : <div className="saved-empty"><h2>No versions yet</h2><p>Save a draft to create the first version snapshot.</p></div>}</section>}

              {active === 'Settings' && <section className="settings-page"><div className="eyebrow"><Settings size={14} /> WORKSPACE PREFERENCES</div><h1>Settings</h1><p className="settings-intro">Manage your workspace details and application preferences.</p><div className="settings-card"><h2>Workspace profile</h2><div className="settings-profile-row"><div className="settings-avatar">TR</div><div><strong>Team workspace</strong><span>Free plan</span></div></div></div><div className="settings-card"><h2>Appearance</h2><div className="settings-theme-row"><span className="settings-theme-swatch" /><div><strong>Current application theme</strong><small>Original BriefReady theme</small></div><span className="settings-current">CURRENT</span></div></div><div className="settings-card"><h2>Privacy</h2><div className="settings-privacy-row"><ShieldCheck size={19} /><div><strong>Your client requests stay private</strong><p>Review every analysis before sharing. BriefReady does not send messages to your clients automatically.</p></div></div></div></section>}

              {active === 'Output' && <><div className="output-module-heading"><div><div className="eyebrow"><Sparkles size={14} /> GENERATED PROJECT OUTPUT</div><h1>Your brief is ready.</h1><p>Review the complete analysis, refine the brief and prepare the next steps.</p></div><button className="secondary-button" onClick={() => setActive('New Brief')}>Back to workspace <ArrowRight size={14} /></button></div>{result ? <section className="results-section output-module"><div className="results-title"><div><div className="eyebrow">ANALYSIS RESULTS</div><h2>Here's what we found</h2><p>Facts, ambiguities and gaps — kept separate so nothing gets assumed.</p></div><div className="result-actions"><button className="secondary-button" onClick={saveDraft}><FileText size={15} /> Save draft</button><button className="secondary-button" onClick={() => copy(fullExport)}><Copy size={15} /> Copy all</button><button className="secondary-button" onClick={() => window.print()}><FileText size={15} /> Print / PDF</button><button className="secondary-button" onClick={() => downloadBrief(fullExport)}><Upload size={15} /> Export</button></div></div>{saveNotice && <div className="save-notice"><CheckCircle2 size={15} />{saveNotice}</div>}{demo && <div className="demo-banner"><AlertCircle size={16} /> Demo preview — live analysis could not be reached.</div>}<div className="summary-grid"><div className="summary-card"><strong>{result.confirmed.length} Confirmed</strong></div><div className="summary-card"><strong>{result.unclear.length} Unclear</strong></div><div className="summary-card"><strong>{result.missing.length} Missing</strong></div></div><div className="analysis-grid"><div className="result-card"><h3>Confirmed requirements</h3>{result.confirmed.map((x, i) => <div className="requirement" key={i}><strong>{x.text}</strong><blockquote>“{x.quote}”</blockquote></div>)}</div><div className="result-card"><h3>Unclear statements</h3>{result.unclear.map((x, i) => <p key={i}>{x}</p>)}</div><div className="result-card"><h3>Missing information</h3>{result.missing.map((x, i) => <p key={i}>{x}</p>)}</div></div><div className="output-grid"><div className="result-card"><h3>Editable project brief</h3><textarea className="brief-editor" value={result.brief} onChange={e => setResult({ ...result, brief: e.target.value })} /></div><div className="result-card"><h3>Deliverables checklist</h3>{result.checklist.map((x, i) => <label className="check-row" key={i}><input type="checkbox" checked={!!checked[i]} onChange={e => setChecked(old => old.map((v, n) => n === i ? e.target.checked : v))} /><span>{x}</span></label>)}</div></div><div className="result-card questions-card"><h3>Questions to ask your client</h3>{result.questions.map((q, i) => <div className="question-row" key={i}><p>{q}</p><button className="icon-button" onClick={() => copy(q)}><Copy size={14} /></button></div>)}</div></section> : <div className="saved-empty"><h2>No generated output yet</h2><p>Generate a brief to see the analysis here.</p><button className="primary-button" onClick={() => setActive('New Brief')}>Create a brief</button></div>}</>}

              <footer className="footer"><span>© 2026 BriefReady</span><span>Clear briefs. Confident work.</span><span><ShieldCheck size={13} /> Built for clarity</span></footer>
            </div>
          </main>
          {mobileNav && <button className="mobile-overlay" onClick={() => setMobileNav(false)} aria-label="Close navigation" />}
        </div>
      </div>
    </>
  )
}
