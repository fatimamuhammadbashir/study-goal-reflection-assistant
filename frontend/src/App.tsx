import { BrowserRouter, Route, Routes } from 'react-router-dom'
import { AppShell } from './components/AppShell'
import { ToastProvider } from './components/ToastProvider'
import GoalPage from './pages/GoalPage'
import GoalsPage from './pages/GoalsPage'
import HowItWorksPage from './pages/HowItWorksPage'
import NotFound from './pages/NotFound'
import WorkspacePage from './pages/WorkspacePage'

export default function App() {
  return (
    <BrowserRouter>
      <ToastProvider>
        <AppShell>
          <Routes>
            <Route path="/" element={<WorkspacePage />} />
            <Route path="/goals" element={<GoalsPage />} />
            <Route path="/goals/:goalId" element={<GoalPage />} />
            <Route path="/how-it-works" element={<HowItWorksPage />} />
            <Route path="*" element={<NotFound />} />
          </Routes>
        </AppShell>
      </ToastProvider>
    </BrowserRouter>
  )
}
