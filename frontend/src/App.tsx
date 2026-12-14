import { useState, useMemo, useEffect } from "react";
import type { FormEvent } from "react";
import {
  AlertCircle, ArrowRight, Check, CheckCircle2, ChevronDown, CircleHelp,
  ClipboardCheck, Copy, FileText, HelpCircle, LayoutDashboard, Loader2,
  LogOut, Menu, MessageSquareText, Plus, Send, Settings, ShieldCheck,
  Sparkles, Upload, WandSparkles, X, Home, CircleHelp as QuestionsIcon,
  ClipboardList, CheckCircle, History, Clock3, Bot
} from 'lucide-react'
import { analyseRequest, saveProjectDraft, getSavedProjects, normaliseSavedAnalysis, updateSavedProject } from './lib/api'
import type { AnalysisResult } from './types'

const example = 'Hey, can you build us a website? Nothing fancy, just something modern that shows our services and lets people contact us. Should be quick, right?'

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
  const [currentProjectId, setCurrentProjectId] = useState<number | null>(null)
  const [approvalStatus, setApprovalStatus] = useState<'In review' | 'Approved'>('In review')
  const [versions, setVersions] = useState<Array<{ id: string; label: string; content: string; createdAt: string }>>([])
  const [chatInput, setChatInput] = useState('')
  const [chatMessages, setChatMessages] = useState<Array<{ role: 'assistant' | 'user'; text: string }>>([{ role: 'assistant', text: 'Hi! I’m your BriefReady assistant. Ask me about requirements, missing details, client questions, project risks or your generated brief.' }])

  useEffect(() => {
    let mounted = true
    getSavedProjects().then(projects => {
      if (!mounted) return
      const remote = projects.filter(p => p.analysis_result).map(p => {
        const stored = p.analysis_result
        const result = normaliseSavedAnalysis(stored)
        return {
          id: String(p.id), title: p.project_title || 'Untitled brief',
          message: p.client_request, result,
          checked: Array.isArray(stored.checked) ? stored.checked : result.checklist.map(() => false),
          savedAt: p.created_at ? new Date(p.created_at).toLocaleString() : 'Saved to database'
        }
      })
      setSavedDrafts(remote)
      localStorage.setItem('briefready-saved-drafts', JSON.stringify(remote))
    }).catch(err => console.warn('Could not load saved projects from backend:', err))
    return () => { mounted = false }
  }, [])

  const completion = useMemo(() => result?.checklist.length ? Math.round(checked.filter(Boolean).length / result.checklist.length * 100) : 0, [checked, result])
  const [scopeUpdate, setScopeUpdate] = useState('')
  const [meetingNotes, setMeetingNotes] = useState('')
  const [scopeFindings, setScopeFindings] = useState<string[]>([])
  const [meetingSummary, setMeetingSummary] = useState('')
  const [clientAnswers, setClientAnswers] = useState<Record<number, string>>({})
  const [approvalNote, setApprovalNote] = useState('')

  const intelligence = useMemo(() => {
    const source = message.toLowerCase()
    const has = (terms: string[]) => terms.some(term => source.includes(term))
    const fields = [
      ['Budget', has(['budget', '₹', 'inr', 'usd', '$', 'cost range'])],
      ['Deadline', has(['deadline', 'due date', 'within ', 'launch date', 'delivery date'])],
      ['Audience / user volume', has(['users', 'customers', 'patients', 'concurrent'])],
      ['Platform', has(['website', 'web app', 'mobile app', 'android', 'ios'])],
      ['Integrations', has(['api', 'integrat', 'gateway', 'third-party'])],
      ['Acceptance criteria', has(['acceptance criteria', 'sign-off', 'definition of done'])],
    ]
    const score = result ? Math.round((fields.filter(x => x[1]).length / fields.length) * 100) : 0
    const domain = /hospital|patient|doctor|clinic|medical/.test(source) ? 'Healthcare' :
      /grocery|groceries|cart|delivery|retail|shop/.test(source) ? 'Commerce & delivery' :
      /school|student|teacher|course/.test(source) ? 'Education' :
      /restaurant|food/.test(source) ? 'Food service' : 'General business'
    const stack = domain === 'Healthcare'
      ? ['React / Next.js frontend', 'FastAPI backend', 'PostgreSQL database', 'Role-based access control', 'Encrypted storage and audit logging']
      : domain === 'Commerce & delivery'
      ? ['React / Next.js frontend', 'FastAPI backend', 'PostgreSQL database', 'Payment gateway integration', 'Maps / delivery tracking API']
      : ['React frontend', 'FastAPI backend', 'PostgreSQL database', 'Cloud object storage', 'Email / notification provider']
    const risks = [
      ...(result?.missing.length ? ['Scope and delivery commitments may be unreliable until missing information is confirmed.'] : []),
      ...( /payment|upi|card|billing/.test(source) ? ['Payment integration requires gateway selection, failure handling, refunds and security review.'] : []),
      ...( /patient|medical|health|hospital/.test(source) ? ['Sensitive health information requires strict access controls, audit trails and applicable privacy review.'] : []),
      ...( /delivery|tracking|location|maps/.test(source) ? ['Real-time location and delivery status depend on third-party services, device permissions and network availability.'] : []),
      ...( /simultaneously|scale|scalable|multiple branches/.test(source) ? ['Concurrency and multi-branch behaviour need load testing and clear data-isolation rules.'] : []),
      ...( /ai|artificial intelligence|recommendation/.test(source) ? ['AI-generated outputs need human review, evaluation and clear limits before production use.'] : []),
    ]
    if (!risks.length) risks.push('Confirm scope, ownership, security, integrations and acceptance criteria before committing to delivery.')
    const conflictPairs: Array<[RegExp, RegExp, string]> = [
      [/cancel.{0,35}(anytime|at any time)/i, /cannot.{0,35}cancel|no cancellation/i, 'Order cancellation rules appear contradictory.'],
      [/unlimited.{0,25}revision/i, /limited.{0,25}revision|\d+ rounds? of revision/i, 'Revision limits appear contradictory.'],
      [/cash on delivery/i, /online payment only|no cash/i, 'Payment method instructions may conflict.'],
      [/public access/i, /private access|authorized users only/i, 'Access requirements may conflict.'],
    ]
    const conflicts = conflictPairs.filter(([a, b]) => a.test(source) && b.test(source)).map(x => x[2])
    const hours = Math.max(40, (result?.confirmed.length || 1) * 12 + (result?.checklist.length || 0) * 5)
    return { fields, score, domain, stack, risks, conflicts, hours, costLow: hours * 25, costHigh: hours * 60 }
  }, [message, result])

  function analyseScopeUpdate() {
    if (!scopeUpdate.trim() || !message.trim()) return
    const terms = scopeUpdate.toLowerCase().match(/[a-z]{4,}/g) || []
    const original = new Set((message.toLowerCase().match(/[a-z]{4,}/g) || []))
    const additions = [...new Set(terms.filter(term => !original.has(term)))].slice(0, 12)
    setScopeFindings(additions.length
      ? [`Potential scope addition: ${scopeUpdate.trim()}`, `New terms not present in the original request: ${additions.join(', ')}.`, 'Review with the client; this is a keyword comparison, not a definitive contractual scope decision.']
      : ['No obvious new keywords were found. Review the wording manually because a semantic change may not introduce new keywords.'])
  }

  function summariseMeeting() {
    const lines = meetingNotes.split(/(?<=[.!?])\\s+|\n+/).map(x => x.trim()).filter(Boolean)
    const decisions = lines.filter(x => /agree|approved|decided|will use|must|should/i.test(x))
    const actions = lines.filter(x => /todo|action|follow up|send|provide|confirm|prepare/i.test(x))
    setMeetingSummary(`MEETING SUMMARY\n${lines.slice(0, 5).join('\n') || 'No meeting notes provided.'}\n\nPOSSIBLE DECISIONS\n${decisions.join('\n') || 'No explicit decisions detected.'}\n\nFOLLOW-UPS\n${actions.join('\n') || 'No explicit follow-ups detected.'}\n\nReview this draft: it is extracted using text patterns, not an automatic speech or transcription service.`)
  }


  async function handleAnalyse() {
    if (!message.trim()) return
    setLoading(true); setError(''); setDemo(false)
    try {
      const data = await analyseRequest(message.trim())
      setResult(data)
      setCurrentProjectId(null)
      setChecked(data.checklist.map(() => false))
      setActive('Output')
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not connect to the analysis service.')
      setResult(null)
      setDemo(false)
    } finally { setLoading(false) }
  }

  function copy(text: string) {
    void navigator.clipboard?.writeText(text)
  }

  function sendChatMessage(text = chatInput) {
    const prompt = text.trim()
    if (!prompt) return
    setChatMessages(old => [...old, { role: 'user', text: prompt }])
    setChatInput('')
    const q = prompt.toLowerCase()
    let answer = ''
    if (!result) {
      answer = `I can help you prepare a stronger brief. Start by pasting the client’s original request under “New Brief” and select Generate Brief. Then I can use the confirmed requirements, unclear statements, missing information and questions shown in your workspace to guide you.

You can also ask me how to write a better client question or what information a project brief should contain.`
    } else if (q.includes('missing') || q.includes('gap') || q.includes('unclear')) {
      answer = `Here are the details that still need clarification:

${result.missing.length ? result.missing.map((x, i) => `${i + 1}. ${x}`).join('\n') : 'No missing information was flagged.'}

${result.unclear.length ? `Unclear statements:\n${result.unclear.map((x, i) => `${i + 1}. ${x}`).join('\n')}` : ''}`
    } else if (q.includes('question') || q.includes('ask client') || q.includes('client')) {
      answer = result.questions.length ? `Suggested questions for your client:\n\n${result.questions.map((x, i) => `${i + 1}. ${x}`).join('\n')}` : 'No client questions were generated for this brief.'
    } else if (q.includes('requirement') || q.includes('confirmed')) {
      answer = result.confirmed.length ? `The confirmed requirements are:\n\n${result.confirmed.map((x, i) => `${i + 1}. ${x.text}\n   Evidence: “${x.quote}”`).join('\n\n')}` : 'No confirmed requirements are available yet.'
    } else if (q.includes('risk') || q.includes('scope')) {
      answer = `Potential areas to review before committing to the scope:\n\n${result.missing.length ? result.missing.map(x => `• ${x}`).join('\n') : 'The analysis did not flag missing information.'}\n\nConfirm the deliverables, exclusions, integrations, budget and deadline with the client. Treat any new request after approval as a possible scope change.`
    } else if (q.includes('summar') || q.includes('brief') || q.includes('project')) {
      answer = `Here’s the current project brief:\n\n${result.brief || 'The brief is empty. Edit or generate it first.'}`
    } else if (q.includes('checklist') || q.includes('deliverable')) {
      answer = result.checklist.length ? `Current deliverables checklist:\n\n${result.checklist.map((x, i) => `${checked[i] ? '☑' : '☐'} ${x}`).join('\n')}` : 'No deliverables have been generated yet.'
    } else {
      answer = `I can help with this project using the current workspace analysis. Try asking about confirmed requirements, missing information, unclear statements, client questions, deliverables, project risks or a summary of the brief.\n\n${result.confirmed.length} confirmed requirements · ${result.unclear.length} unclear statements · ${result.missing.length} missing details.`
    }
    window.setTimeout(() => setChatMessages(old => [...old, { role: 'assistant', text: answer }]), 250)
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
    setSaveNotice('Saving to the database...')
    try {
      let projectId = currentProjectId
      let projectTitle = ''
      if (currentProjectId !== null) {
        await updateSavedProject(currentProjectId, result, checked)
        projectTitle = result.brief.split('\n')[0] || 'Untitled brief'
      } else {
        const saved = await saveProjectDraft(message.trim(), result, checked)
        projectId = saved.project_id
        projectTitle = saved.project_title
        setCurrentProjectId(saved.project_id)
      }
      const draft = {
        id: String(projectId),
        title: (projectTitle || (result.brief.split('\n')[0] || 'Untitled brief')).slice(0, 70),
        message, result, checked, savedAt: new Date().toLocaleString()
      }
      const next = [draft, ...savedDrafts.filter(item => item.id !== draft.id)]
      setVersions(old => [{ id: draft.id, label: `Version ${old.length + 1}`, content: result.brief, createdAt: draft.savedAt }, ...old])
      setSavedDrafts(next)
      localStorage.setItem('briefready-saved-drafts', JSON.stringify(next))
      setSaveNotice(`Saved permanently to PostgreSQL (Project #${projectId}).`)
    } catch (e) {
      setSaveNotice(e instanceof Error ? e.message : 'Draft could not be saved to the database.')
    }
  }

  function openDraft(draft: (typeof savedDrafts)[number]) {
    setMessage(draft.message); setResult(draft.result); setCurrentProjectId(Number(draft.id) || null); setChecked(draft.checked); setDemo(false); setActive('Output'); setSaveNotice('')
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
              <button className={`nav-item ${active === 'Intelligence Hub' ? 'selected' : ''}`} onClick={() => { setActive('Intelligence Hub'); setMobileNav(false) }}><Sparkles size={18} /> Intelligence Hub</button>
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
                <section className="input-panel"><div className="panel-heading"><div className="step-number">01</div><div><h2>Paste the client's request</h2><p>Start with the message exactly as you received it. Don't clean it up.</p></div><span className="input-chip"><MessageSquareText size={14} /> Raw input</span></div><textarea value={message} onChange={e => setMessage(e.target.value)} placeholder="Paste a WhatsApp message, email, or client note here..." /><div className="input-footer"><button className="text-button" onClick={() => setMessage(example)}><Sparkles size={15} /> Use sample request</button><span>{message.length} characters</span><button className="primary-button" disabled={!message.trim() || loading} onClick={handleAnalyse}>{loading ? <><Loader2 className="spin" size={17} /> Analysing...</> : <>Generate Brief <ArrowRight size={17} /></>}</button></div>{error && <div className="error-note"><AlertCircle size={16} /><span>{error}</span></div>}</section>
              </>}

              {active === 'My Briefs' && <section className="saved-briefs-page"><div className="eyebrow"><FileText size={14} /> YOUR WORKSPACE</div><h1>My Briefs</h1><p className="settings-intro">Projects saved in PostgreSQL. Reopen one after refreshing the application.</p>{savedDrafts.length ? <div className="saved-drafts-list">{savedDrafts.map(d => <article className="saved-draft-card" key={d.id}><div><h2>{d.title}</h2><p>Saved {d.savedAt}</p><small>{d.message.slice(0, 150)}{d.message.length > 150 ? '…' : ''}</small></div><button className="secondary-button" onClick={() => openDraft(d)}>Open brief <ArrowRight size={14} /></button></article>)}</div> : <div className="saved-empty"><FileText size={25} /><h2>No saved briefs yet</h2><p>Analyse a client request, then choose Save draft.</p><button className="primary-button" onClick={() => setActive('New Brief')}>Create a brief <ArrowRight size={15} /></button></div>}</section>}

              {active === 'Client Questions' && <section className="settings-page"><div className="eyebrow"><QuestionsIcon size={14} /> CLIENT COMMUNICATION</div><h1>Client Questions</h1><p className="settings-intro">Clarify open points before confirming the project scope.</p>{result?.questions.length ? result.questions.map((q, i) => <article className="saved-draft-card" key={i}><div><h2>Question {i + 1}</h2><p>{q}</p></div><button className="secondary-button" onClick={() => copy(q)}><Copy size={14} /> Copy</button></article>) : <div className="saved-empty"><h2>No questions yet</h2><p>Generate a brief to create prioritised questions for your client.</p><button className="primary-button" onClick={() => setActive('New Brief')}>Create a brief</button></div>}</section>}

              {active === 'Deliverables' && <section className="settings-page"><div className="eyebrow"><ClipboardList size={14} /> PROJECT TRACKING</div><h1>Deliverables</h1><p className="settings-intro">Track the work required to complete the current brief.</p>{result ? <><div className="progress-row"><span>{checked.filter(Boolean).length} of {result.checklist.length} completed</span><strong>{completion}%</strong></div><div className="progress-track"><div style={{ width: `${completion}%` }} /></div><div className="settings-card">{result.checklist.map((item, i) => <label className={`check-row ${checked[i] ? 'is-checked' : ''}`} key={i}><input type="checkbox" checked={!!checked[i]} onChange={e => setChecked(old => old.map((v, n) => n === i ? e.target.checked : v))} /><span className="custom-check"><Check size={12} /></span><span>{item}</span></label>)}</div></> : <div className="saved-empty"><h2>No deliverables yet</h2><p>Generate a brief to create its deliverables checklist.</p><button className="primary-button" onClick={() => setActive('New Brief')}>Create a brief</button></div>}</section>}

              {active === 'Review & Approval' && <section className="settings-page"><div className="eyebrow"><CheckCircle size={14} /> FINAL REVIEW</div><h1>Review &amp; Approval</h1><p className="settings-intro">Review the current brief before marking it ready for approval.</p><div className="settings-card"><h2>Review status: {approvalStatus}</h2><p>{result ? 'A brief is available for review.' : 'Generate a brief before starting review.'}</p>{result && <><textarea className="brief-editor" readOnly value={result.brief} /><div className="result-actions"><button className="secondary-button" onClick={() => setApprovalStatus('In review')}>Keep in review</button><button className="primary-button" onClick={() => setApprovalStatus('Approved')}>Mark approved <Check size={14} /></button></div></>}</div></section>}

              {active === 'Version History' && <section className="settings-page"><div className="eyebrow"><History size={14} /> CHANGE TRACKING</div><h1>Version History</h1><p className="settings-intro">Snapshots are created whenever you save a draft.</p>{versions.length ? versions.map(v => <article className="saved-draft-card" key={v.id}><div><h2>{v.label}</h2><p><Clock3 size={12} /> {v.createdAt}</p><small>{v.content.slice(0, 160)}</small></div><button className="secondary-button" onClick={() => { if (result) setResult({ ...result, brief: v.content }); setActive('Output') }}>Restore version</button></article>) : <div className="saved-empty"><h2>No versions yet</h2><p>Save a draft to create the first version snapshot.</p></div>}</section>}


              {active === 'Intelligence Hub' && <section className="intelligence-page">
                <div className="eyebrow"><Sparkles size={14} /> BRIEFREADY PROJECT INTELLIGENCE</div>
                <h1>Project Intelligence Hub</h1>
                <p className="settings-intro">Turn the current brief into readiness signals, scope checks, risks and a practical handover. Estimates are indicative and must be validated.</p>
                {!result ? <div className="saved-empty"><h2>Analyse a client request first</h2><p>The Intelligence Hub uses the current project's source message and analysis.</p><button className="primary-button" onClick={() => setActive('New Brief')}>Create a brief</button></div> : <>
                  <div className="intelligence-score-grid">
                    <article className="intelligence-tile"><span>PROJECT READINESS</span><strong>{intelligence.score}%</strong><small>Based on 6 information categories found in the request.</small></article>
                    <article className="intelligence-tile"><span>PROJECT DOMAIN</span><strong>{intelligence.domain}</strong><small>Inferred from the client's wording.</small></article>
                    <article className="intelligence-tile"><span>ESTIMATED EFFORT</span><strong>{intelligence.hours}–{Math.round(intelligence.hours * 1.5)} hrs</strong><small>Early planning estimate only.</small></article>
                  </div>
                  <div className="intelligence-grid">
                    <article className="settings-card"><h2>Readiness & missing details</h2><p>These checks show whether the request mentions key planning information.</p>{intelligence.fields.map(([label, present]) => <div className="intelligence-line" key={String(label)}><span>{String(label)}</span><b className={present ? 'signal-good' : 'signal-warn'}>{present ? 'Mentioned' : 'Not found'}</b></div>)}</article>
                    <article className="settings-card"><h2>Risk analysis</h2><p>Potential delivery risks inferred from the request.</p>{intelligence.risks.map((risk, i) => <div className="intelligence-risk" key={i}><b>Risk {i + 1}</b><p>{risk}</p></div>)}</article>
                    <article className="settings-card"><h2>Technology recommendations</h2><p>Suggested starting stack; confirm hosting, compliance and team skills.</p><ul className="intelligence-list">{intelligence.stack.map(x => <li key={x}>{x}</li>)}</ul></article>
                    <article className="settings-card"><h2>Budget planning range</h2><p>Illustrative calculation using {intelligence.hours}–{Math.round(intelligence.hours * 1.5)} hours at ₹25–₹60/hour. Replace these assumptions with local rates and a detailed estimate.</p><strong className="intelligence-budget">₹{Math.round(intelligence.costLow).toLocaleString('en-IN')} – ₹{Math.round(intelligence.costHigh * 1.5).toLocaleString('en-IN')}</strong><small>Not a quotation; excludes taxes, vendor fees and scope changes.</small></article>
                  </div>
                  <article className="settings-card intelligence-wide"><h2>Requirement conflict detector</h2><p>Checks for a small set of common contradictory instructions. Absence of a flag does not prove the brief is conflict-free.</p>{intelligence.conflicts.length ? intelligence.conflicts.map((x, i) => <p className="intelligence-result" key={i}>{x}</p>) : <p className="intelligence-result">No supported contradiction pattern was detected in the current request. Review requirements manually before approval.</p>}</article>
                  <article className="settings-card intelligence-wide"><h2>Change impact guide</h2><p>When a scope update is detected, review these impact areas before agreeing to it.</p><ul className="intelligence-list"><li>Schedule: estimate analysis, implementation and regression-testing effort.</li><li>Cost: re-estimate engineering, infrastructure, vendor and support costs.</li><li>Architecture: check whether data models, permissions or integrations must change.</li><li>Quality: add acceptance criteria and tests for the changed behaviour.</li><li>Dependencies: confirm third-party service availability, pricing and limits.</li></ul></article>
                  <article className="settings-card intelligence-wide"><h2>Scope change detector</h2><p>Compare a new client request with the original message to flag possible additions.</p><textarea className="brief-editor" value={scopeUpdate} onChange={e => setScopeUpdate(e.target.value)} placeholder="Paste the new request or change from the client..." /><button className="primary-button" onClick={analyseScopeUpdate}>Compare scope</button>{scopeFindings.map((x, i) => <p className="intelligence-result" key={i}>{x}</p>)}</article>
                  <article className="settings-card intelligence-wide"><h2>Meeting notes assistant</h2><p>Paste a meeting transcript or notes to extract a draft summary, possible decisions and follow-ups.</p><textarea className="brief-editor" value={meetingNotes} onChange={e => setMeetingNotes(e.target.value)} placeholder="Paste meeting transcript or notes..." /><button className="primary-button" onClick={summariseMeeting}>Extract meeting summary</button>{meetingSummary && <pre className="intelligence-summary">{meetingSummary}</pre>}</article>
                  <article className="settings-card intelligence-wide"><h2>Developer handover pack</h2><p>Use this as a starting point for a technical handover. Verify every item with the client and engineering team.</p><ul className="intelligence-list">{result.confirmed.map((x, i) => <li key={i}>{x.text} — evidence: “{x.quote}”</li>)}{result.checklist.map((x, i) => <li key={`task-${i}`}>Task: {x}</li>)}</ul><button className="secondary-button" onClick={() => downloadBrief(['DEVELOPER HANDOVER', intelligence.domain, '', 'REQUIREMENTS', ...result.confirmed.map(x => `${x.text}\nEvidence: ${x.quote}`), '', 'SUGGESTED STACK', ...intelligence.stack, '', 'RISKS', ...intelligence.risks, '', 'CHECKLIST', ...result.checklist].join('\n'))}>Export handover pack</button></article>
                  <article className="settings-card intelligence-wide"><h2>Client review & approval</h2><p>Local review-state prototype. This does not send a client invitation or create a secure public portal.</p><textarea className="brief-editor" value={approvalNote} onChange={e => setApprovalNote(e.target.value)} placeholder="Add an internal review note..." /><div className="result-actions"><button className="secondary-button" onClick={() => setApprovalStatus('In review')}>Request changes / keep in review</button><button className="primary-button" onClick={() => setApprovalStatus('Approved')}>Mark brief approved</button></div><p className="intelligence-result">Current status: {approvalStatus}{approvalNote ? ` · Note: ${approvalNote}` : ''}</p></article>
                  <article className="settings-card intelligence-wide"><h2>Smart client questionnaire</h2><p>Answer collection preview. Copy questions to send through your preferred client channel.</p>{result.questions.map((q, i) => <label className="question-answer" key={i}><span>{i + 1}. {q}</span><textarea value={clientAnswers[i] || ''} onChange={e => setClientAnswers(old => ({ ...old, [i]: e.target.value }))} placeholder="Record the client's answer..." /></label>)}<button className="secondary-button" onClick={() => copy(result.questions.map((q, i) => `${q}\nAnswer: ${clientAnswers[i] || 'Pending'}`).join('\n\n'))}>Copy questionnaire and answers</button></article>
                </>}
              </section>}

              {active === 'Settings' && <section className="settings-page"><div className="eyebrow"><Settings size={14} /> WORKSPACE PREFERENCES</div><h1>Settings</h1><p className="settings-intro">Manage your workspace details and application preferences.</p><div className="settings-card"><h2>Workspace profile</h2><div className="settings-profile-row"><div className="settings-avatar">TR</div><div><strong>Team workspace</strong><span>Free plan</span></div></div></div><div className="settings-card"><h2>Appearance</h2><div className="settings-theme-row"><span className="settings-theme-swatch" /><div><strong>Current application theme</strong><small>Original BriefReady theme</small></div><span className="settings-current">CURRENT</span></div></div><div className="settings-card"><h2>Privacy</h2><div className="settings-privacy-row"><ShieldCheck size={19} /><div><strong>Your client requests stay private</strong><p>Review every analysis before sharing. BriefReady does not send messages to your clients automatically.</p></div></div></div></section>}

              {active === 'Output' && <><div className="output-module-heading"><div><div className="eyebrow"><Sparkles size={14} /> GENERATED PROJECT OUTPUT</div><h1>Your brief is ready.</h1><p>Review the complete analysis, refine the brief and prepare the next steps.</p></div><button className="secondary-button" onClick={() => setActive('New Brief')}>Back to workspace <ArrowRight size={14} /></button></div>{result ? <section className="results-section output-module"><div className="results-title"><div><div className="eyebrow">ANALYSIS RESULTS</div><h2>Here's what we found</h2><p>Facts, ambiguities and gaps — kept separate so nothing gets assumed.</p></div><div className="result-actions"><button className="secondary-button" onClick={saveDraft}><FileText size={15} /> Save draft</button><button className="secondary-button" onClick={() => copy(fullExport)}><Copy size={15} /> Copy all</button><button className="secondary-button" onClick={() => window.print()}><FileText size={15} /> Print / PDF</button><button className="secondary-button" onClick={() => downloadBrief(fullExport)}><Upload size={15} /> Export</button></div></div>{saveNotice && <div className="save-notice"><CheckCircle2 size={15} />{saveNotice}</div>}{demo && <div className="demo-banner"><AlertCircle size={16} /> Demo preview — live analysis could not be reached.</div>}<div className="summary-grid"><div className="summary-card"><strong>{result.confirmed.length} Confirmed</strong></div><div className="summary-card"><strong>{result.unclear.length} Unclear</strong></div><div className="summary-card"><strong>{result.missing.length} Missing</strong></div></div><div className="analysis-grid"><div className="result-card"><h3>Confirmed requirements</h3>{result.confirmed.map((x, i) => <div className="requirement" key={i}><strong>{x.text}</strong><blockquote>“{x.quote}”</blockquote></div>)}</div><div className="result-card"><h3>Unclear statements</h3>{result.unclear.map((x, i) => <p key={i}>{x}</p>)}</div><div className="result-card"><h3>Missing information</h3>{result.missing.map((x, i) => <p key={i}>{x}</p>)}</div></div><div className="output-grid"><div className="result-card"><h3>Editable project brief</h3><textarea className="brief-editor" value={result.brief} onChange={e => setResult({ ...result, brief: e.target.value })} /></div><div className="result-card"><h3>Deliverables checklist</h3>{result.checklist.map((x, i) => <label className="check-row" key={i}><input type="checkbox" checked={!!checked[i]} onChange={e => setChecked(old => old.map((v, n) => n === i ? e.target.checked : v))} /><span>{x}</span></label>)}</div></div><div className="result-card questions-card"><h3>Questions to ask your client</h3>{result.questions.map((q, i) => <div className="question-row" key={i}><p>{q}</p><button className="icon-button" onClick={() => copy(q)}><Copy size={14} /></button></div>)}</div></section> : <div className="saved-empty"><h2>No generated output yet</h2><p>Generate a brief to see the analysis here.</p><button className="primary-button" onClick={() => setActive('New Brief')}>Create a brief</button></div>}</>}

              <footer className="footer"><span>© 2026 BriefReady</span><span>Clear briefs. Confident work.</span><span><ShieldCheck size={13} /> Built for clarity</span></footer>
            </div>
          </main>
          <aside className="workspace-chat" aria-label="BriefReady AI assistant">
            <div className="chat-heading"><div className="chat-bot-icon"><Bot size={19} /></div><div><strong>BriefReady AI</strong><span><i /> Workspace assistant</span></div><button className="chat-clear" title="Clear chat" onClick={() => setChatMessages([{ role: 'assistant', text: 'Chat cleared. What would you like help with?' }])}><X size={15} /></button></div>
            <div className="chat-context"><Sparkles size={13} /> {result ? 'Using your current project analysis' : 'Ready to help with your brief'}</div>
            <div className="chat-messages" aria-live="polite">
              {chatMessages.map((item, index) => <div className={`chat-message ${item.role}`} key={index}>{item.role === 'assistant' && <span className="chat-message-avatar"><Bot size={13} /></span>}<p>{item.text}</p></div>)}
            </div>
            <div className="chat-suggestions"><span>TRY ASKING</span><button onClick={() => sendChatMessage('What information is missing?')}>What’s missing?</button><button onClick={() => sendChatMessage('Suggest questions to ask the client')}>Client questions</button><button onClick={() => sendChatMessage('Summarise my project brief')}>Summarise brief</button></div>
            <form className="chat-composer" onSubmit={e => { e.preventDefault(); sendChatMessage() }}><input value={chatInput} onChange={e => setChatInput(e.target.value)} placeholder="Ask about your project..." aria-label="Message the AI assistant" /><button type="submit" disabled={!chatInput.trim()} aria-label="Send message"><Send size={16} /></button></form>
            <div className="chat-disclaimer">Assistant responses are based on the analysis currently shown in this workspace.</div>
          </aside>
          {mobileNav && <button className="mobile-overlay" onClick={() => setMobileNav(false)} aria-label="Close navigation" />}
        </div>
      </div>
    </>
  )
}
