import { describe, expect, it, vi } from 'vitest'
import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { api } from '../api'
import { goalDetailFixture, metaFixture, proposalFixture } from '../test/testData'
import { renderWithProviders } from '../test/render'
import type { JournalFormValues } from '../components/JournalComposer'
import { ProposalView } from '../components/ProposalView'

const values: JournalFormValues = {
  journalText: metaFixture.samples[0].text,
  title: 'Biology exam next week',
  motivation: 'I want to know which topics I can explain.',
  availableMinutes: 180,
  sessionMinutes: 25,
  confidence: 2,
  weekStart: '2026-11-30',
  focusAreaId: '',
}

describe('ProposalView', () => {
  it('shows the proposed workload, cues and prompts before confirmation', () => {
    renderWithProviders(
      <ProposalView
        proposal={proposalFixture}
        values={values}
        meta={metaFixture}
        onBack={() => undefined}
      />,
    )

    expect(
      screen.getByRole('heading', { name: 'Retrieval practice: 2 focused sessions' }),
    ).toBeInTheDocument()
    expect(screen.getByText('Nothing saved yet')).toBeInTheDocument()
    expect(screen.getByText(/The plan uses 50 of your reported 180/)).toBeInTheDocument()
    expect(screen.getByText(/smallest honest version/i)).toBeInTheDocument()
    expect(screen.getByText('Reported barriers')).toBeInTheDocument()
  })

  it('confirms the edited goal through the API', async () => {
    const user = userEvent.setup()
    const confirm = vi.spyOn(api, 'confirm').mockResolvedValue(goalDetailFixture)

    renderWithProviders(
      <ProposalView
        proposal={proposalFixture}
        values={values}
        meta={metaFixture}
        onBack={() => undefined}
      />,
    )

    const title = screen.getByLabelText('Goal title')
    await user.clear(title)
    await user.type(title, 'My retrieval week')
    await user.selectOptions(screen.getByLabelText('Planned sessions'), '1')
    await user.click(screen.getByRole('button', { name: /Confirm weekly goal/i }))

    expect(confirm).toHaveBeenCalledWith(
      expect.objectContaining({
        journal_text: values.journalText,
        title: 'My retrieval week',
        planned_sessions: 1,
        focus_area_id: 'retrieval_practice',
        confidence: 2,
      }),
    )
    expect(await screen.findByText('Weekly goal confirmed')).toBeInTheDocument()
  })

  it('requires a title before confirmation', async () => {
    const user = userEvent.setup()
    const confirm = vi.spyOn(api, 'confirm')
    renderWithProviders(
      <ProposalView
        proposal={proposalFixture}
        values={values}
        meta={metaFixture}
        onBack={() => undefined}
      />,
    )

    await user.clear(screen.getByLabelText('Goal title'))
    await user.click(screen.getByRole('button', { name: /Confirm weekly goal/i }))

    expect(screen.getByText(/Give the goal a short title/i)).toBeInTheDocument()
    expect(confirm).not.toHaveBeenCalled()
  })
})
