import { Link, NavLink, Outlet } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'
import type { Role } from '../api/types'
import { BrandMark } from './BrandMark'

export const ROLE_LABEL: Record<Role, string> = {
  ADMIN: 'Адміністратор',
  MANAGER: 'Керівник / куратор',
  MEMBER: 'Учасник',
}

export function Layout() {
  const { user, logout, hasRole } = useAuth()
  return (
    <>
      <header className="topbar">
        <div className="topbar__inner">
          <Link to="/repositories" className="brand">
            <BrandMark />
            <span>Repository Analyzer</span>
          </Link>
          <nav className="nav" aria-label="Основна навігація">
            <NavLink to="/repositories">Репозиторії</NavLink>
            <NavLink to="/history">Історія аналізів</NavLink>
            {hasRole('ADMIN') && <NavLink to="/users">Користувачі</NavLink>}
          </nav>
          <div className="topbar__user">
            <div className="who">
              <span className="who__name">{user?.name}</span>
              <span className="who__role">{user && ROLE_LABEL[user.role]}</span>
            </div>
            <button className="btn btn--ghost" onClick={logout}>
              Вийти
            </button>
          </div>
        </div>
      </header>
      <main className="page">
        <Outlet />
      </main>
    </>
  )
}
