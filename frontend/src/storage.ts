import type { GoalDetail, GoalListItem, ProgressSummary, SavedGoal } from './types'

const KEY = 'study-lantern-goals-v1'

interface StoredGoal {
  goal: SavedGoal
  summary: ProgressSummary
  saved_at: string
}

function readAll(): StoredGoal[] {
  try {
    const raw = localStorage.getItem(KEY)
    if (!raw) return []
    const parsed = JSON.parse(raw)
    if (!Array.isArray(parsed)) return []
    return parsed.filter(
      (item): item is StoredGoal =>
        Boolean(
          item &&
            typeof item === 'object' &&
            item.goal &&
            typeof item.goal.goal_id === 'string' &&
            item.summary &&
            typeof item.summary.completion_percent === 'number',
        ),
    )
  } catch {
    return []
  }
}

function writeAll(goals: StoredGoal[]) {
  try {
    localStorage.setItem(KEY, JSON.stringify(goals))
  } catch {
    // Private browsing or a full quota should not break the page; the user can
    // still review the current detail in memory.
  }
}

export function saveGoalDetail(detail: GoalDetail) {
  const goals = readAll().filter(
    (item) => item.goal.goal_id !== detail.goal.goal_id,
  )
  goals.unshift({
    goal: detail.goal,
    summary: detail.summary,
    saved_at: new Date().toISOString(),
  })
  writeAll(goals)
}

export function loadGoal(goalId: string): StoredGoal | null {
  return readAll().find((item) => item.goal.goal_id === goalId) || null
}

export function listLocalGoals(): GoalListItem[] {
  return readAll().map(({ goal, summary }) => ({
    goal_id: goal.goal_id,
    title: goal.title,
    focus_area_id: goal.focus_area_id,
    focus_area_name: goal.focus_area_name,
    week_start: goal.week_start,
    status: goal.status,
    planned_sessions: goal.planned_sessions,
    session_minutes: goal.session_minutes,
    planned_minutes: goal.planned_minutes,
    checkin_count: summary.checkin_count,
    sessions_logged: summary.sessions_logged,
    minutes_logged: summary.minutes_logged,
    completion_percent: summary.completion_percent,
    trend: summary.trend,
    created_at: goal.created_at,
    updated_at: goal.updated_at,
  }))
}

export function removeLocalGoal(goalId: string) {
  writeAll(readAll().filter((item) => item.goal.goal_id !== goalId))
}

export const LOCAL_GOAL_KEY = KEY
