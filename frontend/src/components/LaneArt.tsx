import type { ReactElement } from 'react'
import { LANES } from '../libr/theme'

/** Декоративна схема гілок: кілька доріжок з комітами та злиттями. Детермінована — без випадковості. */
export function LaneArt() {
  const lanes = 5
  const rows = 14
  const gx = 54
  const gy = 46
  const x = (l: number) => 40 + l * gx
  const y = (r: number) => 30 + r * gy
  // у кожній доріжці коміт є не в кожному рядку
  const has = (l: number, r: number) => (l * 7 + r * 3 + (l * r) % 4) % 5 !== 0 && r >= l
  const nodes: { l: number; r: number }[] = []
  for (let l = 0; l < lanes; l++) for (let r = 0; r < rows; r++) if (has(l, r)) nodes.push({ l, r })

  const links: ReactElement[] = []
  for (let l = 0; l < lanes; l++) {
    const rs = nodes.filter((n) => n.l === l).map((n) => n.r)
    for (let i = 1; i < rs.length; i++)
      links.push(<line key={`v${l}-${i}`} x1={x(l)} y1={y(rs[i - 1])} x2={x(l)} y2={y(rs[i])} stroke={LANES[l]} strokeWidth="2" opacity=".55" />)
  }
  // злиття: з кожної доріжки в сусідню
  for (let l = 1; l < lanes; l++) {
    const r = l * 2 + 2
    if (has(l, r) && has(l - 1, r + 1))
      links.push(
        <path key={`m${l}`} d={`M${x(l)} ${y(r)} C${x(l)} ${y(r) + 28}, ${x(l - 1)} ${y(r + 1) - 28}, ${x(l - 1)} ${y(r + 1)}`} fill="none" stroke={LANES[l]} strokeWidth="2" opacity=".55" />,
      )
  }
  return (
    <svg className="laneart" viewBox={`0 0 ${x(lanes - 1) + 40} ${y(rows - 1) + 30}`} aria-hidden="true" preserveAspectRatio="xMidYMid slice">
      {links}
      {nodes.map((n) => (
        <circle key={`${n.l}-${n.r}`} cx={x(n.l)} cy={y(n.r)} r="5" fill="#13202B" stroke={LANES[n.l]} strokeWidth="2.5" />
      ))}
    </svg>
  )
}
