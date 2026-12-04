import { beforeEach, describe, expect, it } from 'vitest'
import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import {
  completedDetailFixture,
  goalDetailFixture,
} from '../test/testData'
import { saveGoalDetail } from '../storage'
import { renderWithProviders } from '../test/render'
import GoalsPage from './GoalsPage'

const completedDetail = {
  ...completedDetailFixture,
  goal: {
    ...completedDetailFixture.goal,
    goal_id: 'GOAL-20261204-180001-ABCDEF',
    title: 'Draft and revise the essay',
    focus_area_id: 'writing',
    focus_area_name: 'Writing',
    status: 'completed' as const,
  },
}

function seedGoals() {
  saveGoalDetail(goalDetailFixture)
  saveGoalDetail(completedDetail)
}

describe('GoalsPage', () => {
  beforeEach(() => {
    seedGoals()
  })

  it('lists active and completed goals from local storage', async () => {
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
    expect(screen.queryByText('Draft and revise the essay')).not.toBeInTheDocument()
  })

  it('shows an empty state with a route to the reflection desk', async () => {
    localStorage.clear()

    renderWithProviders(<GoalsPage />)

    expect(await screen.findByText('No weekly goals yet')).toBeInTheDocument()
    expect(
      screen.getByRole('link', { name: /Open the reflection desk/i }),
    ).toHaveAttribute('href', '/')
  })

  it('ignores malformed local storage', async () => {
    localStorage.setItem('study-lantern-goals-v1', '{not json')
    renderWithProviders(<GoalsPage />)
    expect(await screen.findByText('No weekly goals yet')).toBeInTheDocument()
  })
})

