# Integration contract for the BriefReady team

## Module interface
- Python import: `from briefready_ai.engine import analyze_request`
- Input: one string containing the raw client request
- Output: JSON-serializable dictionary matching `AnalysisResponse`
- HTTP: `POST /api/v1/ai/analyze` with `{"request_text": "..."}`

## Responsibilities
- Mokshagna: analysis logic and this response contract.
- Poojitha: register router, authentication, persistence, save/edit workflow.
- Sudeshna: consume collections and render/edit the result.
- Rahul: persist original request, analysis result, and edited brief in the
  agreed database schema.
- Sarasij: test edge cases, evidence grounding, and regressions.

## Contract rules
1. Do not rename response keys without agreement across backend and frontend.
2. Confirmed and unclear items must carry an exact `source_quote`.
3. Missing items have `source_quote: null`.
4. Never use missing or unclear items as confirmed brief facts.
5. The AI module does not save data or send client messages.
6. Keep API versioning under `/api/v1/`.
