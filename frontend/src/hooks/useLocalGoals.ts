import { useState } from 'react'
import { listLocalGoals } from '../storage'
import type { GoalsResponse } from '../types'

export function useLocalGoals(): {
  data: GoalsResponse
  loading: false
  error: null
  reload: () => void
} {
  const [token, setToken] = useState(0)
  const goals = listLocalGoals()
  void token
  return {
    data: {
      count: goals.length,
      total: goals.length,
      limit: 100,
      goals,
    },
    loading: false,
    error: null,
    reload: () => setToken((value) => value + 1),
  }
}
