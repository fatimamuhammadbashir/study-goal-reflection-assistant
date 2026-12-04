import { describe, expect, it, vi } from 'vitest'
import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Route, Routes } from 'react-router-dom'
import { api, ApiError } from '../api'
import {
  checkedInDetailFixture,
  completedDetailFixture,
  goalDetailFixture,
  goalFixture,
  metaFixture,
} from '../test/testData'
import { renderWithProviders } from '../test/render'
import GoalPage from './GoalPage'

function renderGoal(goalId = goalFixture.goal_id) {
  return renderWithProviders(
    <Routes>
      <Route path="/goals/:goalId" element={<GoalPage />} />
    </Routes>,
    { route: `/goals/${goalId}` },
  )
}

describe('GoalPage', () => {
  it('shows the confirmed goal, sparse-data caveat and prompts', async () => {
    vi.spyOn(api, 'meta').mockResolvedValue(metaFixture)
    vi.spyOn(api, 'goal').mockResolvedValue(goalDetailFixture)

    renderGoal()

    expect(
      await screen.findByRole('heading', {
        name: 'Retrieval practice: 2 focused sessions',
      }),
    ).toBeInTheDocument()
    expect(screen.getAllByText(/No check-ins yet/i).length).toBeGreaterThan(0)
    expect(screen.getAllByText(/at least two check-ins/i).length).toBeGreaterThan(0)
    expect(screen.getAllByText(/not a judgement/i).length).toBeGreaterThan(0)
    expect(screen.getByText('Log a check-in')).toBeInTheDocument()
  })

  it('logs a check-in and updates the summary', async () => {
    const user = userEvent.setup()
    vi.spyOn(api, 'meta').mockResolvedValue(metaFixture)
    vi.spyOn(api, 'goal').mockResolvedValue(goalDetailFixture)
    const compute = vi
      .spyOn(api, 'compute')
      .mockResolvedValue(checkedInDetailFixture)

    renderGoal()
    await screen.findByRole('heading', {
      name: 'Retrieval practice: 2 focused sessions',
    })
    await user.click(screen.getByRole('button', { name: /Save check-in/i }))

    expect(compute).toHaveBeenCalledWith(
      expect.objectContaining({ goal_id: goalFixture.goal_id }),
      {
        checkin: expect.objectContaining({
          minutes: 25,
          sessions: 1,
          confidence_after: 3,
        }),
      },
    )
    expect(
      await screen.findByText(/Check-in saved. The summary and next action/i),
    ).toBeInTheDocument()
    await waitFor(() =>
      expect(screen.getByText('50% of sessions')).toBeInTheDocument(),
    )
  })

  it('marks an active goal complete', async () => {
    const user = userEvent.setup()
    vi.spyOn(api, 'meta').mockResolvedValue(metaFixture)
    vi.spyOn(api, 'goal').mockResolvedValue(goalDetailFixture)
    const compute = vi
      .spyOn(api, 'compute')
      .mockResolvedValue(completedDetailFixture)

    renderGoal()
    await screen.findByRole('heading', {
      name: 'Retrieval practice: 2 focused sessions',
    })
    await user.click(screen.getByRole('button', { name: /Mark complete/i }))

    expect(compute).toHaveBeenCalledWith(
      expect.objectContaining({ goal_id: goalFixture.goal_id }),
      { complete: true },
    )
    expect((await screen.findAllByText('Completed')).length).toBeGreaterThan(0)
    expect(screen.getByText('Week closed')).toBeInTheDocument()
  })

  it('shows an error for an unknown goal', async () => {
    vi.spyOn(api, 'meta').mockResolvedValue(metaFixture)
    vi.spyOn(api, 'goal').mockRejectedValue(
      new ApiError({ type: 'not_found', message: 'Goal not found.' }),
    )

    renderGoal('GOAL-20261204-180000-FFFFFF')

    expect(
      await screen.findByText('That goal could not be opened'),
    ).toBeInTheDocument()
    expect(screen.getByText('Goal not found.')).toBeInTheDocument()
  })
})
