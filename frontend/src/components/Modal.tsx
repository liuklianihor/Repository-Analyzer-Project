import { useEffect, useRef, type ReactNode } from 'react'

/** Модальне вікно на нативному <dialog>: фокус-трап та Esc працюють «з коробки». */
export function Modal({ open, onClose, title, children }: { open: boolean; onClose: () => void; title: string; children: ReactNode }) {
  const ref = useRef<HTMLDialogElement>(null)
  useEffect(() => {
    const dlg = ref.current
    if (!dlg) return
    if (open && !dlg.open) dlg.showModal()
    if (!open && dlg.open) dlg.close()
  }, [open])
  return (
    <dialog ref={ref} className="modal" onClose={onClose} onClick={(e) => e.target === ref.current && onClose()}>
      {open && (
        <div className="modal__body">
          <h2 className="modal__title">{title}</h2>
          {children}
        </div>
      )}
    </dialog>
  )
}
