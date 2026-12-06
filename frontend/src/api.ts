export interface VisualQuestion {
  id: string
  image_id: string
  question_type: string
  difficulty: string
  question_text: string
  reference_answer: string
  status: string
  evidence_json: string
}

const apiKey = import.meta.env.VITE_VISUFORGE_API_KEY as string | undefined

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(path, {
    ...options,
    headers: { 'Content-Type': 'application/json', ...(apiKey ? { 'x-api-key': apiKey } : {}) }
  })
  if (!response.ok) throw new Error(`Request failed: ${response.status}`)
  return response.json()
}

export const getQuestions = () => request<{ questions: VisualQuestion[] }>('/api/questions?limit=200')
export const getStats = () => request<{ total: number; validated: number; invalid: number; by_type: Array<{ question_type: string; count: number }> }>('/api/questions/statistics')
export const validateQuestion = (id: string) => request<{ valid: boolean; errors: string[] }>(`/api/questions/${id}/validate`, { method: 'POST' })
export const exportQuestions = (format: 'json' | 'zip') => request<{ format: string; file_path: string }>(`/api/questions/export/${format}`, { method: 'POST' })
