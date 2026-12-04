import { describe, expect, it, vi } from 'vitest'
import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { api, ApiError } from '../api'
import { goalListItemFixture } from '../test/testData'
import { renderWithProviders } from '../test/render'
import GoalsPage from './GoalsPage'

const completedGoal = {
  ...goalListItemFixture,
  goal_id: 'GOAL-20261204-180001-ABCDEF',
  title: 'Draft and revise the essay',
  focus_area_id: 'writing',
  focus_area_name: 'Writing',
  status: 'completed' as const,
  completion_percent: 100,
  sessions_logged: 3,
  planned_sessions: 3,
  trend: 'complete' as const,
}

describe('GoalsPage', () => {
  it('lists active and completed goals', async () => {
    vi.spyOn(api, 'goals').mockResolvedValue({
      count: 2,
      total: 2,
      limit: 100,
      goals: [goalListItemFixture, completedGoal],
    })

    renderWithProviders(<GoalsPage />)

    expect(
      await screen.findByRole('heading', {
        name: 'Retrieval practice: 2 focused sessions',
      }),
    ).toBeInTheDocument()
    expect(
      screen.getByRole('heading', { name: 'Draft and revise the essay' }),
    ).toBeInTheDocument()
    expect(screen.getAllByText('Completed').length).toBeGreaterThan(0)
    expect(screen.getByText(/Self-reported sessions only/i)).toBeInTheDocument()
  })

  it('filters goals by status and search', async () => {
    const user = userEvent.setup()
    vi.spyOn(api, 'goals').mockResolvedValue({
      count: 2,
      total: 2,
      limit: 100,
      goals: [goalListItemFixture, completedGoal],
    })

    renderWithProviders(<GoalsPage />)
    await screen.findByRole('heading', {
      name: 'Retrieval practice: 2 focused sessions',
    })

    await user.click(screen.getByRole('button', { name: /^Completed/ }))
    expect(
      screen.queryByText('Retrieval practice: 2 focused sessions'),
    ).not.toBeInTheDocument()
    expect(screen.getByText('Draft and revise the essay')).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: /^All goals/ }))
    await user.type(screen.getByLabelText('Search goals'), 'retrieval')
    expect(
      screen.getByText('Retrieval practice: 2 focused sessions'),
    ).toBeInTheDocument()
    expect(
      screen.queryByText('Draft and revise the essay'),
    ).not.toBeInTheDocument()
  })

  it('shows an empty state with a route to the reflection desk', async () => {
    vi.spyOn(api, 'goals').mockResolvedValue({
      count: 0,
      total: 0,
      limit: 100,
      goals: [],
    })

    renderWithProviders(<GoalsPage />)

    expect(await screen.findByText('No weekly goals yet')).toBeInTheDocument()
    expect(
      screen.getByRole('link', { name: /Open the reflection desk/i }),
    ).toHaveAttribute('href', '/')
  })

  it('shows a retryable error', async () => {
    vi.spyOn(api, 'goals').mockRejectedValue(
      new ApiError({ type: 'network_error', message: 'Service offline.' }),
    )

    renderWithProviders(<GoalsPage />)

    expect(
      await screen.findByText('Weekly goals could not be loaded'),
    ).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /Try again/i })).toBeInTheDocument()
  })
})
