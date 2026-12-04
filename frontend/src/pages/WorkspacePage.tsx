import { useState } from 'react'
import { Link } from 'react-router-dom'
import {
  ArrowRight,
  CheckCircle2,
  ClipboardCheck,
  Compass,
  FolderOpen,
  ListChecks,
  Scale,
  ShieldCheck,
  Sparkles,
} from 'lucide-react'
import { JournalComposer, type JournalFormValues } from '../components/JournalComposer'
import { PageHeader } from '../components/PageHeader'
import { ProposalView } from '../components/ProposalView'
import { ErrorState, LoadingState } from '../components/States'
import { useMeta } from '../hooks/useApiResources'
import type { Proposal } from '../types'
import { formatNumber } from '../utils'

export default function WorkspacePage() {
  const meta = useMeta()
  const [proposal, setProposal] = useState<Proposal | null>(null)
  const [values, setValues] = useState<JournalFormValues | null>(null)

  function handleProposed(nextProposal: Proposal, nextValues: JournalFormValues) {
    setProposal(nextProposal)
    setValues(nextValues)
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  return (
    <>
      <PageHeader
        eyebrow="Weekly reflection desk"
        title="Turn a study journal into one honest week."
        description="Describe what is happening, how much time you really have and how confident you feel. Study Lantern proposes a small weekly goal with reflective prompts — then waits for you to confirm or change it."
        action={
          <Link to="/goals" className="button button-secondary">
            <FolderOpen size={15} />
            Weekly goals
          </Link>
        }
      />

      {meta.data ? (
        <div className="stat-strip" aria-label="Study Lantern overview">
          <div className="stat">
            <span className="stat-icon" aria-hidden="true">
              <Compass size={18} />
            </span>
            <span className="stat-copy">
              <span className="stat-label">Active goals</span>
              <strong>{formatNumber(meta.data.counts.active_goals)}</strong>
              <em>Current weekly plans</em>
            </span>
          </div>
          <div className="stat">
            <span className="stat-icon" aria-hidden="true">
              <CheckCircle2 size={18} />
            </span>
            <span className="stat-copy">
              <span className="stat-label">Completed</span>
              <strong>{formatNumber(meta.data.counts.completed_goals)}</strong>
              <em>Closed with reflection</em>
            </span>
          </div>
          <div className="stat">
            <span className="stat-icon" aria-hidden="true">
              <ClipboardCheck size={18} />
            </span>
            <span className="stat-copy">
              <span className="stat-label">Check-ins logged</span>
              <strong>{formatNumber(meta.data.counts.checkins)}</strong>
              <em>Self-reported sessions</em>
            </span>
          </div>
          <div className="stat">
            <span className="stat-icon" aria-hidden="true">
              <Sparkles size={18} />
            </span>
            <span className="stat-copy">
              <span className="stat-label">Reviewed prompts</span>
              <strong>{formatNumber(meta.data.prompt_count)}</strong>
              <em>Fixed prompt bank</em>
            </span>
          </div>
        </div>
      ) : null}

      {meta.loading ? (
        <section className="panel">
          <LoadingState label="Loading the reflection desk" rows={5} />
        </section>
      ) : meta.error || !meta.data ? (
        <ErrorState
          title="The reflection desk could not load"
          message={meta.error ?? 'The service returned no configuration.'}
          onRetry={meta.reload}
        />
      ) : proposal && values ? (
        <ProposalView
          proposal={proposal}
          values={values}
          meta={meta.data}
          onBack={() => setProposal(null)}
        />
      ) : (
        <div className="workspace-grid">
          <div className="workspace-main">
            <JournalComposer meta={meta.data} onProposed={handleProposed} />
          </div>
          <aside className="workspace-aside" aria-label="How Study Lantern works">
            <section className="panel compact-panel">
              <span className="eyebrow">The loop</span>
              <h2>Journal → proposal → confirmation</h2>
              <ol className="step-list">
                <li>
                  <span className="step-number">1</span>
                  <div>
                    <strong>Write what is real</strong>
                    <p>
                      Time, energy, confidence and the study task. Sparse details
                      are allowed; the tool does not fill them with guesses.
                    </p>
                  </div>
                </li>
                <li>
                  <span className="step-number">2</span>
                  <div>
                    <strong>Inspect the proposal</strong>
                    <p>
                      Focus cues, barriers, workload assumptions and prompts are
                      shown before anything is saved.
                    </p>
                  </div>
                </li>
                <li>
                  <span className="step-number">3</span>
                  <div>
                    <strong>Confirm or change it</strong>
                    <p>
                      The confirmed goal is yours. You can reduce the sessions or
                      revise the outcome.
                    </p>
                  </div>
                </li>
                <li>
                  <span className="step-number">4</span>
                  <div>
                    <strong>Log check-ins, not verdicts</strong>
                    <p>
                      Progress is only what you report. Two check-ins are a tiny
                      sample, and the interface says so.
                    </p>
                  </div>
                </li>
              </ol>
              <Link to="/how-it-works" className="text-link">
                Read the guardrails <ArrowRight size={14} />
              </Link>
            </section>

            <section className="panel guardrail-panel">
              <div className="guardrail-icon" aria-hidden="true">
                <ShieldCheck size={22} />
              </div>
              <h2>No ability judgement</h2>
              <ul className="check-list">
                <li>
                  <Scale size={15} aria-hidden="true" />
                  Confidence is self-reported and only used to size the week.
                </li>
                <li>
                  <ListChecks size={15} aria-hidden="true" />
                  Success criteria describe actions, not grades or mastery.
                </li>
                <li>
                  <ShieldCheck size={15} aria-hidden="true" />
                  One check-in never produces a trend or confidence average.
                </li>
              </ul>
              <p className="fine-print">
                The planner cannot know your ability from a journal entry, and it
                never pretends to.
              </p>
            </section>
          </aside>
        </div>
      )}
    </>
  )
}
