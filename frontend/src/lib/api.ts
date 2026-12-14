import type { AnalysisResult } from '../types'

const API_BASE = (import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000').replace(/\/$/, '')

function asStringArray(value: unknown, keys: string[] = ['text', 'description', 'item', 'question']): string[] {
  if (!Array.isArray(value)) return []
  return value.map(item => {
    if (typeof item === 'string') return item
    if (item && typeof item === 'object') {
      const record = item as Record<string, unknown>
      for (const key of keys) if (typeof record[key] === 'string') return record[key] as string
    }
    return ''
  }).filter(Boolean)
}

export function normaliseSavedAnalysis(data: any): AnalysisResult {
  const confirmedRaw = data.confirmed ?? data.confirmed_requirements ?? data.requirements?.confirmed ?? []
  const confirmed = Array.isArray(confirmedRaw) ? confirmedRaw.map((item: any) => {
    if (typeof item === 'string') return { text: item, quote: item }
    return {
      text: String(item.text ?? item.requirement ?? item.description ?? ''),
      quote: String(item.quote ?? item.source_quote ?? item.evidence ?? '')
    }
  }).filter((item: any) => item.text) : []

  const briefData = data.brief ?? data.project_brief ?? data.editable_brief ?? ''
  const brief = typeof briefData === 'string' ? briefData : [
    briefData.project_overview ? `PROJECT OVERVIEW\n${briefData.project_overview}` : '',
    Array.isArray(briefData.deliverables) ? `\nDELIVERABLES\n${briefData.deliverables.map((x: string) => `- ${x}`).join('\n')}` : '',
    Array.isArray(briefData.scope_notes) ? `\nSCOPE NOTES\n${briefData.scope_notes.map((x: string) => `- ${x}`).join('\n')}` : '',
    Array.isArray(briefData.unresolved_fields) ? `\nUNRESOLVED FIELDS\n${briefData.unresolved_fields.map((x: string) => `- ${x}`).join('\n')}` : '',
    briefData.definition_of_done ? `\nDEFINITION OF DONE\n${briefData.definition_of_done}` : ''
  ].filter(Boolean).join('\n')

  return {
    confirmed,
    unclear: asStringArray(data.unclear ?? data.unclear_statements ?? data.ambiguous ?? data.requirements?.unclear, ['text', 'description', 'reason']),
    missing: asStringArray(data.missing ?? data.missing_information ?? data.gaps ?? data.requirements?.missing, ['text', 'description', 'reason']),
    brief,
    checklist: asStringArray(data.checklist ?? data.deliverables_checklist, ['item', 'text', 'description']),
    questions: (Array.isArray(data.questions ?? data.client_questions ?? data.prioritised_questions) ? (data.questions ?? data.client_questions ?? data.prioritised_questions).map((q: any) => typeof q === 'string' ? q : `${String(q.priority ?? 'medium').toUpperCase()} PRIORITY — ${String(q.question ?? q.text ?? '')}`).filter(Boolean) : [])
  }
}

export async function analyseRequest(message: string): Promise<AnalysisResult> {
  const response = await fetch(`${API_BASE}/api/v1/ai/analyze`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
    body: JSON.stringify({ request_text: message })
  })
  if (!response.ok) {
    const detail = await response.text().catch(() => '')
    throw new Error(`Analysis failed (${response.status}). ${detail || 'Check the backend URL and API route.'}`)
  }
  return normaliseSavedAnalysis(await response.json())
}


export async function saveProjectDraft(message: string, result: AnalysisResult, checked: boolean[] = []): Promise<{ project_id: number; project_title: string }> {
  const response = await fetch(`${API_BASE}/api/v1/projects/save`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
    body: JSON.stringify({ client_request: message, analysis_result: result, checked })
  })
  if (!response.ok) {
    const detail = await response.text().catch(() => '')
    throw new Error(`Could not save draft (${response.status}). ${detail || 'Check the backend connection.'}`)
  }
  return response.json()
}


export async function getSavedProjects(): Promise<Array<{ id: number; project_title: string; client_request: string; analysis_result: any; created_at: string }>> {
  const response = await fetch(`${API_BASE}/api/v1/projects`, { headers: { Accept: 'application/json' } })
  if (!response.ok) throw new Error(`Could not load saved projects (${response.status}).`)
  const data = await response.json()
  return Array.isArray(data.projects) ? data.projects : []
}

export async function updateSavedProject(id: number, result: AnalysisResult, checked: boolean[]): Promise<void> {
  const response = await fetch(`${API_BASE}/api/v1/projects/${id}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
    body: JSON.stringify({ analysis_result: result, checked })
  })
  if (!response.ok) throw new Error(`Could not update project (${response.status}).`)
}
