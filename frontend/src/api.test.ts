import { describe, expect, it, vi } from 'vitest'
import { api, ApiError } from './api'
import {
  checkedInDetailFixture,
  goalDetailFixture,
  goalFixture,
  proposalFixture,
} from './test/testData'

function response(body: unknown, status = 200) {
  return {
    ok: status >= 200 && status < 300,
    status,
    text: async () => JSON.stringify(body),
  } as Response
}

describe('Study Lantern API client', () => {
  it('posts a journal proposal with the original path header', async () => {
    const fetchMock = vi.fn().mockResolvedValue(response(proposalFixture))
    vi.stubGlobal('fetch', fetchMock)

    const result = await api.propose({
      journal_text: 'A journal entry long enough to be useful.',
      available_minutes: 180,
      session_minutes: 25,
      confidence: 2,
      week_start: '2026-11-30',
    })

    expect(result.goal.focus_area_id).toBe('retrieval_practice')
    const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit]
    expect(url).toBe('/api/proposals')
    expect(init.method).toBe('POST')
    expect(init.headers).toMatchObject({
      'Content-Type': 'application/json',
      'X-Original-Path': '/api/proposals',
    })
    expect(JSON.parse(String(init.body))).toMatchObject({
      available_minutes: 180,
      confidence: 2,
    })
  })

  it('confirms a goal and loads it by encoded id', async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(response(goalDetailFixture, 201))
      .mockResolvedValueOnce(response(goalDetailFixture))
    vi.stubGlobal('fetch', fetchMock)

    await api.confirm({
      journal_text: 'Journal text',
      available_minutes: 180,
      session_minutes: 25,
      confidence: 2,
      week_start: '2026-11-30',
      title: 'Goal',
      outcome: 'Outcome',
      planned_sessions: 2,
    })
    await api.goal('GOAL 1/unsafe')

    expect(fetchMock.mock.calls[0][0]).toBe('/api/goals')
    expect(fetchMock.mock.calls[1][0]).toBe('/api/goals/GOAL%201%2Funsafe')
  })

  it('posts a check-in to the goal endpoint', async () => {
    const fetchMock = vi.fn().mockResolvedValue(response(checkedInDetailFixture, 201))
    vi.stubGlobal('fetch', fetchMock)

    const detail = await api.checkin(goalFixture.goal_id, {
      session_date: '2026-12-01',
      minutes: 25,
      sessions: 1,
      confidence_after: 3,
      note: 'Focused.',
    })

    expect(detail.summary.checkin_count).toBe(1)
    expect(fetchMock.mock.calls[0][0]).toBe(
      `/api/goals/${goalFixture.goal_id}/checkins`,
    )
  })

  it('computes a stateless preview for a locally stored goal', async () => {
    const fetchMock = vi.fn().mockResolvedValue(response(checkedInDetailFixture))
    vi.stubGlobal('fetch', fetchMock)

    const detail = await api.compute(goalFixture, {
      checkin: {
        session_date: '2026-12-01',
        minutes: 25,
        sessions: 1,
        confidence_after: 3,
      },
    })

    expect(detail.summary.checkin_count).toBe(1)
    const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit]
    expect(url).toBe('/api/compute')
    expect(init.headers).toMatchObject({ 'X-Original-Path': '/api/compute' })
    expect(JSON.parse(String(init.body))).toMatchObject({
      goal: expect.objectContaining({ goal_id: goalFixture.goal_id }),
      checkin: expect.objectContaining({ minutes: 25 }),
    })
  })
  it('surfaces a structured validation error', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        response(
          {
            error: {
              type: 'validation_error',
              message: 'Journal text is too short.',
              field: 'journal_text',
            },
          },
          400,
        ),
      ),
    )

    await expect(
      api.propose({
        journal_text: 'Short.',
        available_minutes: 180,
        session_minutes: 25,
        confidence: 2,
        week_start: '2026-11-30',
      }),
    ).rejects.toMatchObject({
      name: 'ApiError',
      type: 'validation_error',
      status: 400,
      field: 'journal_text',
    } satisfies Partial<ApiError>)
  })
})
