import type {
  ApiErrorShape,
  CheckInPayload,
  ConfirmPayload,
  GoalDetail,
  GoalsResponse,
  HealthResponse,
  Meta,
  Proposal,
  ProposePayload,
  SampleJournal,
  SavedGoal,
} from './types'

const API_BASE = (import.meta.env.VITE_API_BASE as string | undefined) ?? ''

export class ApiError extends Error {
  type: string
  status: number
  field?: string

  constructor(payload: ApiErrorShape['error'], status = 0) {
    super(payload.message)
    this.name = 'ApiError'
    this.type = payload.type
    this.status = status
    this.field = payload.field
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response
  try {
    response = await fetch(`${API_BASE}${path}`, {
      ...init,
      headers: {
        Accept: 'application/json',
        'X-Original-Path': path,
        ...(init?.headers ?? {}),
      },
    })
  } catch {
    throw new ApiError(
      {
        type: 'network_error',
        message:
          'Could not reach the Study Lantern service. Start it with "python app.py serve-ui", then reload this page.',
      },
      0,
    )
  }

  const text = await response.text()
  let payload: unknown = null
  if (text) {
    try {
      payload = JSON.parse(text)
    } catch {
      payload = null
    }
  }

  if (!response.ok) {
    const errorPayload = (payload as ApiErrorShape | null)?.error
    throw new ApiError(
      errorPayload ?? {
        type: 'request_failed',
        message: `The service returned status ${response.status}.`,
      },
      response.status,
    )
  }

  return payload as T
}

function jsonBody(payload: unknown): RequestInit {
  return {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  }
}

export const api = {
  health: (signal?: AbortSignal) =>
    request<HealthResponse>('/api/health', { signal }),

  meta: (signal?: AbortSignal) => request<Meta>('/api/meta', { signal }),

  samples: (signal?: AbortSignal) =>
    request<{ count: number; samples: SampleJournal[] }>('/api/samples', {
      signal,
    }),

  goals: (limit = 100, signal?: AbortSignal) =>
    request<GoalsResponse>(`/api/goals?limit=${limit}`, { signal }),

  goal: (goalId: string, signal?: AbortSignal) =>
    request<GoalDetail>(`/api/goals/${encodeURIComponent(goalId)}`, {
      signal,
    }),

  propose: (payload: ProposePayload, signal?: AbortSignal) =>
    request<Proposal>('/api/proposals', { ...jsonBody(payload), signal }),

  confirm: (payload: ConfirmPayload, signal?: AbortSignal) =>
    request<GoalDetail>('/api/goals', { ...jsonBody(payload), signal }),

  checkin: (
    goalId: string,
    payload: CheckInPayload,
    signal?: AbortSignal,
  ) =>
    request<GoalDetail>(
      `/api/goals/${encodeURIComponent(goalId)}/checkins`,
      { ...jsonBody(payload), signal },
    ),

  complete: (goalId: string, signal?: AbortSignal) =>
    request<GoalDetail>(
      `/api/goals/${encodeURIComponent(goalId)}/complete`,
      { ...jsonBody({}), signal },
    ),

  compute: (
    goal: SavedGoal,
    options: { checkin?: CheckInPayload; complete?: boolean } = {},
    signal?: AbortSignal,
  ) =>
    request<GoalDetail>('/api/compute', {
      ...jsonBody({
        goal,
        ...(options.checkin ? { checkin: options.checkin } : {}),
        ...(options.complete ? { complete: true } : {}),
      }),
      signal,
    }),
}
