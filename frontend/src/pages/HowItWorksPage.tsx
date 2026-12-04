import { Link } from 'react-router-dom'
import {
  ArrowRight,
  BookOpenCheck,
  CalendarDays,
  CheckCircle2,
  ClipboardCheck,
  Compass,
  FileText,
  Gauge,
  Lightbulb,
  Lock,
  Scale,
  Sparkles,
  Target,
  XCircle,
} from 'lucide-react'
import { PageHeader } from '../components/PageHeader'
import { Pill } from '../components/Pill'
import { useMeta } from '../hooks/useApiResources'
import { formatMinutes, pluralise } from '../utils'

export default function HowItWorksPage() {
  const meta = useMeta()

  return (
    <>
      <PageHeader
        eyebrow="How it works"
        title="A small plan, made from what you actually said."
        description="Study Lantern reads a journal entry for literal study cues, proposes a bounded weekly workload, retrieves reflective prompts and asks you to confirm the goal. Progress is only what you log."
        action={
          <Link to="/" className="button button-primary">
            <Compass size={16} /> Start a reflection
          </Link>
        }
      />

      <div className="how-grid">
        <div className="how-main">
          <section className="panel how-section">
            <div className="how-heading">
              <span className="how-icon">
                <Scale size={20} aria-hidden="true" />
              </span>
              <div>
                <span className="eyebrow">The hard part</span>
                <h2>Sparse data cannot tell a story about ability</h2>
              </div>
            </div>
            <p>
              A journal entry is a snapshot written in a particular mood on a
              particular day. It can tell the tool that retrieval practice came up
              and that time feels short. It cannot tell whether you are â€œgood at
              biologyâ€ or likely to pass an exam.
            </p>
            <div className="export-rules">
              <div>
                <XCircle size={17} aria-hidden="true" />
                <div>
                  <strong>No ability score</strong>
                  <p>
                    Confidence is self-reported, stored as yours, and used only to
                    cap the proposalâ€™s session count.
                  </p>
                </div>
              </div>
              <div>
                <XCircle size={17} aria-hidden="true" />
                <div>
                  <strong>No trend from one check-in</strong>
                  <p>
                    A single check-in is shown as a data point. Averages and pace
                    language wait for a second check-in.
                  </p>
                </div>
              </div>
              <div>
                <XCircle size={17} aria-hidden="true" />
                <div>
                  <strong>No implied grade</strong>
                  <p>
                    Success criteria describe sessions and reflection, not mastery
                    or a predicted result.
                  </p>
                </div>
              </div>
              <div>
                <XCircle size={17} aria-hidden="true" />
                <div>
                  <strong>No hidden model</strong>
                  <p>
                    Focus areas, phrases, barriers and prompts are reviewed data.
                    There is no external AI call.
                  </p>
                </div>
              </div>
            </div>
          </section>

          <section className="panel how-section">
            <div className="how-heading">
              <span className="how-icon">
                <FileText size={20} aria-hidden="true" />
              </span>
              <div>
                <span className="eyebrow">Step 1 Â· Journal cues</span>
                <h2>Literal matching, not mind reading</h2>
              </div>
            </div>
            <p>
              The journal is normalised and compared with reviewed phrases and
              keywords for six study focus areas and five barriers. A phrase match
              weighs more than a keyword. If two focus areas tie, the tool reports
              an ambiguous cue and asks you to choose; it does not break the tie
              silently.
            </p>
            <ul className="how-checklist">
              <li>
                <CheckCircle2 size={16} aria-hidden="true" />
                Focus areas: retrieval practice, problem sets, reading and notes,
                writing, project build and exam review.
              </li>
              <li>
                <CheckCircle2 size={16} aria-hidden="true" />
                Barriers: limited time, low confidence, focus, materials and energy.
              </li>
              <li>
                <CheckCircle2 size={16} aria-hidden="true" />
                Up to four literal cue sentences are shown before confirmation, then
                discarded. Only matched terms, counts and barriers remain.
              </li>
            </ul>
          </section>

          <section className="panel how-section">
            <div className="how-heading">
              <span className="how-icon">
                <Target size={20} aria-hidden="true" />
              </span>
              <div>
                <span className="eyebrow">Step 2 Â· Workload</span>
                <h2>A realistic plan uses less than the time available</h2>
              </div>
            </div>
            <p>
              The planner calculates how many sessions fit inside your reported
              time, then applies a buffer, the configured session options and a
              self-reported confidence cap. It never schedules every available
              minute.
            </p>
            <div className="limit-grid">
              <div>
                <span>Available time</span>
                <strong>
                  {meta.data
                    ? `${formatMinutes(meta.data.input.min_journal_characters > 0 ? meta.data.planning.min_available_minutes : 45)}â€“${formatMinutes(meta.data.planning.max_available_minutes)}`
                    : 'Reported by you'}
                </strong>
              </div>
              <div>
                <span>Session length</span>
                <strong>
                  {meta.data
                    ? meta.data.planning.session_minute_options
                        .map((value) => `${value}m`)
                        .join(', ')
                    : 'Fixed options'}
                </strong>
              </div>
              <div>
                <span>Maximum sessions</span>
                <strong>{meta.data ? meta.data.planning.max_sessions : 'Six'}</strong>
              </div>
            </div>
            <p>
              You can change the title, outcome and number of sessions before
              confirming. The server still checks that the workload fits your
              reported time; it refuses a plan that does not.
            </p>
          </section>

          <section className="panel how-section">
            <div className="how-heading">
              <span className="how-icon">
                <Lightbulb size={20} aria-hidden="true" />
              </span>
              <div>
                <span className="eyebrow">Step 3 Â· Prompts</span>
                <h2>Retrieval from a reviewed prompt bank</h2>
              </div>
            </div>
            <p>
              Prompts are retrieved by phase (plan, check-in, end of week), focus
              area and barrier. A promptâ€™s match reasons are shown so you can see
              why it appeared. The bank contains no advice about ability or
              predicted performance.
            </p>
            <div className="review-flow">
              <div>
                <Pill tone="info">Planning</Pill>
                <p>Bound the week before starting.</p>
              </div>
              <span className="flow-arrow" aria-hidden="true">
                <ArrowRight size={16} />
              </span>
              <div>
                <Pill tone="warning">Check-in</Pill>
                <p>Notice what helped or got in the way.</p>
              </div>
              <span className="flow-arrow" aria-hidden="true">
                <ArrowRight size={16} />
              </span>
              <div>
                <Pill tone="success">End of week</Pill>
                <p>Keep, reduce or change one thing.</p>
              </div>
            </div>
          </section>

          <section className="panel how-section">
            <div className="how-heading">
              <span className="how-icon">
                <Gauge size={20} aria-hidden="true" />
              </span>
              <div>
                <span className="eyebrow">Step 4 Â· Progress</span>
                <h2>Check-ins are data, not a verdict</h2>
              </div>
            </div>
            <p>
              Every check-in records the date, minutes, sessions and confidence
              after the session. The summary compares logged sessions with the
              plan and the expected pace for the day. With zero or one check-in,
              the interface withholds averages and trend claims.
            </p>
            <div className="data-caveat">
              <ClipboardCheck size={17} aria-hidden="true" />
              <div>
                <strong>Two check-ins are still a tiny sample</strong>
                <p>
                  The wording stays descriptive: â€œ2 of 4 planned sessions logged,â€
                  not â€œyou are improving.â€
                </p>
              </div>
            </div>
            <p>
              The next action is selected by a named rule and shows the data it
              used. It may ask for a smaller session, a partial-session log, a
              reflection, or simply to continue the plan.
            </p>
          </section>

          <section className="panel how-section">
            <div className="how-heading">
              <span className="how-icon">
                <Lock size={20} aria-hidden="true" />
              </span>
              <div>
                <span className="eyebrow">Privacy</span>
                <h2>What is stored and what disappears</h2>
              </div>
            </div>
            <ul className="how-checklist">
              <li>
                <CheckCircle2 size={16} aria-hidden="true" />
                The raw journal is used for the proposal and confirmation, then
                discarded.
              </li>
              <li>
                <CheckCircle2 size={16} aria-hidden="true" />
                The saved goal keeps matched phrases, keywords, counts, barriers and
                the focus cue â€” not full journal sentences.
              </li>
              <li>
                <CheckCircle2 size={16} aria-hidden="true" />
                Check-in notes are stored because you explicitly entered them on the
                goal.
              </li>
              <li>
                <XCircle size={16} aria-hidden="true" />
                No account, external API, analytics, API key or model call.
              </li>
            </ul>
          </section>

          <section className="panel tech-panel">
            <div>
              <span className="eyebrow">Honest technology</span>
              <h2>Deterministic rules, visible limitations</h2>
              <p>
                Study Lantern is a Python standard-library service and a React
                client. Focus areas, barriers and prompts are reviewed JSON data.
                There is no language model, no generated journal summary and no
                attempt to infer ability from sparse evidence.
              </p>
            </div>
            <div className="tech-badges">
              <Pill tone="success">No external AI</Pill>
              <Pill tone="success">Self-reported check-ins</Pill>
              <Pill tone="success">Named next-action rules</Pill>
              <Pill tone="success">Raw journal discarded</Pill>
            </div>
          </section>
        </div>

        <aside className="how-aside">
          <section className="panel compact-panel">
            <BookOpenCheck size={20} aria-hidden="true" />
            <h2>In one sentence</h2>
            <p>
              Study Lantern turns a journal into a confirmable, bounded weekly plan,
              then uses only your check-ins to summarise progress without claiming
              to know your ability.
            </p>
            <Link to="/" className="button button-primary">
              Write a reflection <ArrowRight size={15} />
            </Link>
          </section>

          <section className="panel compact-panel">
            <Sparkles size={20} aria-hidden="true" />
            <h2>What makes a useful entry</h2>
            <ul className="check-list">
              <li>What you are trying to study.</li>
              <li>How much time you actually have.</li>
              <li>What has been getting in the way.</li>
              <li>One result that would make the week worthwhile.</li>
            </ul>
          </section>

          <section className="panel compact-panel">
            <CalendarDays size={20} aria-hidden="true" />
            <h2>What the week contains</h2>
            <p className="fine-print">
              {meta.data
                ? `${pluralise(meta.data.prompt_count, 'reviewed prompt')} across three phases, ${pluralise(meta.data.focus_areas.length, 'focus area')} and ${pluralise(meta.data.planning.max_sessions, 'maximum session')}.`
                : 'A bounded plan, prompts and self-reported check-ins.'}
            </p>
            <p className="fine-print">
              The sample journals are synthetic and safe to edit.
            </p>
          </section>
        </aside>
      </div>
    </>
  )
}

