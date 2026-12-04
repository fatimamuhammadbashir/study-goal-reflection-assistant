import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  CalendarRange,
  CheckCircle2,
  Compass,
  FolderOpen,
  Search,
  Target,
} from 'lucide-react'
import { GoalCard } from '../components/GoalCard'
import { PageHeader } from '../components/PageHeader'
import { EmptyState, ErrorState, LoadingState } from '../components/States'
import { useLocalGoals } from '../hooks/useLocalGoals'
import type { GoalListItem } from '../types'
import { formatNumber, formatPercent } from '../utils'

type StatusFilter = 'all' | 'active' | 'completed'

function matchesStatus(goal: GoalListItem, filter: StatusFilter) {
  return filter === 'all' || goal.status === filter
}

export default function GoalsPage() {
  const goals = useLocalGoals()
  const [query, setQuery] = useState('')
  const [filter, setFilter] = useState<StatusFilter>('all')

  const visible = useMemo(() => {
    const items = goals.data?.goals ?? []
    const needle = query.trim().toLowerCase()
    return items.filter((goal) => {
      if (!matchesStatus(goal, filter)) return false
      if (!needle) return true
      return [goal.goal_id, goal.title, goal.focus_area_name, goal.week_start]
        .join(' ')
        .toLowerCase()
        .includes(needle)
    })
  }, [filter, goals.data, query])

  const counts = useMemo(() => {
    const items = goals.data?.goals ?? []
    return {
      all: items.length,
      active: items.filter((goal) => goal.status === 'active').length,
      completed: items.filter((goal) => goal.status === 'completed').length,
      average:
        items.length === 0
          ? 0
          : Math.round(
              items.reduce((sum, goal) => sum + goal.completion_percent, 0) /
                items.length,
            ),
    }
  }, [goals.data])

  return (
    <>
      <PageHeader
        eyebrow="Weekly goals"
        title="Small plans, kept honestly."
        description="Open a week to inspect the confirmed plan, self-reported check-ins, progress summary and one next action. Nothing here measures ability."
        action={
          <Link to="/" className="button button-primary">
            <Compass size={16} /> New reflection
          </Link>
        }
      />

      {goals.data ? (
        <>
          <div className="stat-strip" aria-label="Goal library facts">
            <div className="stat">
              <span className="stat-icon" aria-hidden="true">
                <FolderOpen size={18} />
              </span>
              <span className="stat-copy">
                <span className="stat-label">Saved goals</span>
                <strong>{formatNumber(counts.all)}</strong>
                <em>One record per confirmed week</em>
              </span>
            </div>
            <div className="stat">
              <span className="stat-icon" aria-hidden="true">
                <Target size={18} />
              </span>
              <span className="stat-copy">
                <span className="stat-label">Active</span>
                <strong>{formatNumber(counts.active)}</strong>
                <em>Still open for check-ins</em>
              </span>
            </div>
            <div className="stat">
              <span className="stat-icon" aria-hidden="true">
                <CheckCircle2 size={18} />
              </span>
              <span className="stat-copy">
                <span className="stat-label">Completed</span>
                <strong>{formatNumber(counts.completed)}</strong>
                <em>Closed with a reflection</em>
              </span>
            </div>
            <div className="stat">
              <span className="stat-icon" aria-hidden="true">
                <CalendarRange size={18} />
              </span>
              <span className="stat-copy">
                <span className="stat-label">Average completion</span>
                <strong>{formatPercent(counts.average)}</strong>
                <em>Self-reported sessions only</em>
              </span>
            </div>
          </div>

          <div className="library-toolbar">
            <div className="search-field">
              <Search size={16} aria-hidden="true" />
              <label htmlFor="goal-search" className="visually-hidden">
                Search goals
              </label>
              <input
                id="goal-search"
                type="search"
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                placeholder="Search title, focus area or week"
              />
            </div>
            <div className="segmented" role="group" aria-label="Filter goals">
              {(
                [
                  ['all', 'All goals'],
                  ['active', 'Active'],
                  ['completed', 'Completed'],
                ] as Array<[StatusFilter, string]>
              ).map(([value, label]) => (
                <button
                  key={value}
                  type="button"
                  className={`segment ${filter === value ? 'active' : ''}`}
                  aria-pressed={filter === value}
                  onClick={() => setFilter(value)}
                >
                  {label}
                  <span className="segment-count">{counts[value]}</span>
                </button>
              ))}
            </div>
            <span className="result-count">
              {visible.length} of {counts.all}
            </span>
          </div>
        </>
      ) : null}

      {goals.loading ? (
        <section className="panel">
          <LoadingState label="Loading saved goals" rows={4} />
        </section>
      ) : goals.error ? (
        <ErrorState
          title="Weekly goals could not be loaded"
          message={goals.error}
          onRetry={goals.reload}
        />
      ) : goals.data && goals.data.count === 0 ? (
        <EmptyState
          icon={<Compass size={22} />}
          title="No weekly goals yet"
          message="Start with a short journal entry. You will see a proposal before anything is saved."
          action={
            <Link to="/" className="button button-primary">
              Open the reflection desk
            </Link>
          }
        />
      ) : visible.length === 0 ? (
        <EmptyState
          icon={<Search size={22} />}
          title="No goals match those filters"
          message="Try a different search or switch back to all goals."
          action={
            <button
              type="button"
              className="button button-secondary"
              onClick={() => {
                setQuery('')
                setFilter('all')
              }}
            >
              Clear filters
            </button>
          }
        />
      ) : (
        <div className="deck-grid">
          {visible.map((goal) => (
            <GoalCard key={goal.goal_id} goal={goal} />
          ))}
        </div>
      )}

      <p className="log-footnote">
        Completion percentages describe logged sessions, not effort, intelligence
        or ability.
      </p>
    </>
  )
}
