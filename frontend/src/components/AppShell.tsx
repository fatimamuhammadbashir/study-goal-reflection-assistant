import { useEffect, useRef, useState, type ReactNode } from 'react'
import { Link, NavLink, useLocation } from 'react-router-dom'
import {
  BookOpenCheck,
  FolderOpen,
  Lightbulb,
  Menu,
  PenLine,
  ShieldCheck,
  X,
} from 'lucide-react'
import { useHealth } from '../hooks/useApiResources'

const navItems = [
  { to: '/', label: 'Reflection desk', icon: PenLine, end: true },
  { to: '/goals', label: 'Weekly goals', icon: FolderOpen, end: false },
  { to: '/how-it-works', label: 'How it works', icon: BookOpenCheck, end: false },
]

function pageLabel(pathname: string): string {
  if (pathname === '/') return 'Study Lantern · Weekly reflection desk'
  if (pathname.startsWith('/goals/')) return 'Goal detail · Study Lantern'
  if (pathname.startsWith('/goals')) return 'Weekly goals · Study Lantern'
  if (pathname.startsWith('/how-it-works')) return 'How it works · Study Lantern'
  return 'Page not found · Study Lantern'
}

export function AppShell({ children }: { children: ReactNode }) {
  const location = useLocation()
  const [menuOpen, setMenuOpen] = useState(false)
  const health = useHealth()
  const menuButtonRef = useRef<HTMLButtonElement>(null)
  const closeButtonRef = useRef<HTMLButtonElement>(null)
  const previousPath = useRef(location.pathname)

  useEffect(() => {
    document.title = pageLabel(location.pathname)
  }, [location.pathname])

  useEffect(() => {
    if (previousPath.current === location.pathname) return
    previousPath.current = location.pathname
    if (menuOpen) setMenuOpen(false)
  }, [location.pathname, menuOpen])

  useEffect(() => {
    if (!menuOpen) return
    const previousOverflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    closeButtonRef.current?.focus()

    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setMenuOpen(false)
    }
    document.addEventListener('keydown', onKeyDown)

    return () => {
      document.removeEventListener('keydown', onKeyDown)
      document.body.style.overflow = previousOverflow
      menuButtonRef.current?.focus()
    }
  }, [menuOpen])

  const status = health.error
    ? { label: 'Service offline', tone: 'offline' }
    : health.data
      ? { label: 'Service connected', tone: 'online' }
      : { label: 'Checking service', tone: 'checking' }

  return (
    <>
      <a className="skip-link" href="#main-content">
        Skip to content
      </a>

      <header className="topbar">
        <div className="topbar-inner">
          <Link to="/" className="brand">
            <span className="brand-mark" aria-hidden="true">
              <Lightbulb size={20} />
            </span>
            <span className="brand-copy">
              <strong>Study Lantern</strong>{' '}
              <em>Weekly reflection desk</em>
            </span>
          </Link>

          <nav className="desktop-nav" aria-label="Main navigation">
            {navItems.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                className={({ isActive }) =>
                  `nav-link ${isActive ? 'active' : ''}`
                }
              >
                <item.icon size={15} aria-hidden="true" />
                {item.label}
              </NavLink>
            ))}
          </nav>

          <div className="topbar-tools">
            <span
              className={`health-pill health-${status.tone}`}
              title={health.error ?? status.label}
            >
              <span className="health-dot" aria-hidden="true" />
              <span className="health-label">{status.label}</span>
            </span>
            <button
              ref={menuButtonRef}
              type="button"
              className="icon-button mobile-menu"
              aria-label="Open menu"
              aria-controls="mobile-nav"
              aria-expanded={menuOpen}
              onClick={() => setMenuOpen(true)}
            >
              <Menu size={20} />
            </button>
          </div>
        </div>
      </header>

      {menuOpen ? (
        <>
          <button
            type="button"
            className="scrim"
            aria-label="Close menu"
            tabIndex={-1}
            onClick={() => setMenuOpen(false)}
          />
          <div
            id="mobile-nav"
            className="mobile-nav"
            role="dialog"
            aria-modal="true"
            aria-label="Main navigation"
          >
            <div className="mobile-nav-head">
              <span className="eyebrow">Navigate</span>
              <button
                ref={closeButtonRef}
                type="button"
                className="icon-button"
                aria-label="Close menu"
                onClick={() => setMenuOpen(false)}
              >
                <X size={18} />
              </button>
            </div>
            <nav aria-label="Mobile navigation">
              {navItems.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.end}
                  className={({ isActive }) =>
                    `mobile-nav-link ${isActive ? 'active' : ''}`
                  }
                  onClick={() => setMenuOpen(false)}
                >
                  <item.icon size={18} aria-hidden="true" />
                  <span>{item.label}</span>
                </NavLink>
              ))}
            </nav>
            <div className="mobile-nav-foot">
              <ShieldCheck size={15} aria-hidden="true" />
              Self-reported data · no ability claims
            </div>
          </div>
        </>
      ) : null}

      <main id="main-content" className="page" tabIndex={-1}>
        {children}
      </main>

      <footer className="site-footer">
        <div className="footer-inner">
          <span>Study Lantern · reflective weekly planning</span>
          <span className="footer-meta">
            Deterministic · self-reported check-ins · no external AI
          </span>
        </div>
      </footer>
    </>
  )
}
