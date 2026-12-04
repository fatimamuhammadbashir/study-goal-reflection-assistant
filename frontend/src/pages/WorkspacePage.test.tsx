import { describe, expect, it, vi } from 'vitest'
import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { api } from '../api'
import { metaFixture, proposalFixture } from '../test/testData'
import { renderWithProviders } from '../test/render'
import WorkspacePage from './WorkspacePage'

async function ready() {
  await screen.findByRole('button', { name: /Load sample: Biology exam next week/ })
}

describe('WorkspacePage', () => {
  it('shows the reflection desk and synthetic samples', async () => {
    vi.spyOn(api, 'meta').mockResolvedValue(metaFixture)

    renderWithProviders(<WorkspacePage />)
    await ready()

    expect(
      screen.getByRole('heading', {
        name: /Turn a study journal into one honest week/i,
      }),
    ).toBeInTheDocument()
    expect(screen.getByText('Active goals')).toBeInTheDocument()
    expect(
      screen.getByRole('button', { name: /Load sample: Persuasive essay draft/ }),
    ).toBeInTheDocument()
    expect(screen.getByLabelText('Journal entry')).toHaveValue('')
  })

  it('loads a sample journal into the composer', async () => {
    const user = userEvent.setup()
    vi.spyOn(api, 'meta').mockResolvedValue(metaFixture)

    renderWithProviders(<WorkspacePage />)
    await ready()
    await user.click(
      screen.getByRole('button', { name: /Load sample: Biology exam next week/ }),
    )

    expect(screen.getByLabelText('Journal entry')).toHaveValue(
      metaFixture.samples[0].text,
    )
    expect(screen.getByLabelText('Minutes available this week')).toHaveValue(180)
    expect(screen.getByLabelText('Preferred session length')).toHaveValue('25')
    expect(screen.getByLabelText('Self-reported confidence')).toHaveValue('2')
  })

  it('rejects a short journal before calling the service', async () => {
    const user = userEvent.setup()
    vi.spyOn(api, 'meta').mockResolvedValue(metaFixture)
    const propose = vi.spyOn(api, 'propose')

    renderWithProviders(<WorkspacePage />)
    await ready()
    await user.click(screen.getByRole('button', { name: /Propose a weekly goal/i }))

    expect(
      screen.getByText(/Write at least 40 characters/i),
    ).toBeInTheDocument()
    expect(propose).not.toHaveBeenCalled()
  })

  it('proposes a weekly goal from a loaded journal', async () => {
    const user = userEvent.setup()
    vi.spyOn(api, 'meta').mockResolvedValue(metaFixture)
    const propose = vi.spyOn(api, 'propose').mockResolvedValue(proposalFixture)

    renderWithProviders(<WorkspacePage />)
    await ready()
    await user.click(
      screen.getByRole('button', { name: /Load sample: Biology exam next week/ }),
    )
    await user.click(screen.getByRole('button', { name: /Propose a weekly goal/i }))

    expect(
      await screen.findByRole('heading', {
        name: 'Retrieval practice: 2 focused sessions',
      }),
    ).toBeInTheDocument()
    expect(propose).toHaveBeenCalledWith(
      expect.objectContaining({
        journal_text: metaFixture.samples[0].text,
        available_minutes: 180,
        session_minutes: 25,
        confidence: 2,
      }),
    )
    expect(screen.getByText('Nothing saved yet')).toBeInTheDocument()
  })

  it('shows a retryable error when configuration is unavailable', async () => {
    vi.spyOn(api, 'meta').mockRejectedValue(new Error('service offline'))

    renderWithProviders(<WorkspacePage />)

    expect(
      await screen.findByText('The reflection desk could not load'),
    ).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /Try again/i })).toBeInTheDocument()
  })
})

