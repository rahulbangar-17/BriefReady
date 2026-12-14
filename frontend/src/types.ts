export type ConfirmedItem = { text: string; quote: string }
export type AnalysisResult = {
  confirmed: ConfirmedItem[]
  unclear: string[]
  missing: string[]
  brief: string
  checklist: string[]
  questions: string[]
}
