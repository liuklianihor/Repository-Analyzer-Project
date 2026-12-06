import type { ReactNode } from 'react'
import { BrandMark } from './BrandMark'
import { LaneArt } from './LaneArt'

/** Спільна розмітка сторінок входу: темна панель зі схемою гілок і форма праворуч. */
export function AuthShell({ title, children, footer }: { title: string; children: ReactNode; footer?: ReactNode }) {
  return (
    <div className="auth">
      <aside className="auth__art">
        <div className="auth__brand">
          <BrandMark size={32} />
          <span>Repository Analyzer</span>
        </div>
        <LaneArt />
        <p className="auth__claim">Хто, коли і скільки зробив у репозиторії — без ручного аналізу git log.</p>
      </aside>
      <main className="auth__form">
        <div className="auth__card">
          <h1>{title}</h1>
          {children}
          {footer && <p className="auth__footer">{footer}</p>}
        </div>
      </main>
    </div>
  )
}
