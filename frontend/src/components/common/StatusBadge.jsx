const tones = { system: 'text-system', evidence: 'text-evidence', success: 'text-[#66866f]' }

export function StatusBadge({ children, tone = 'system' }) {
  return <span className={`technical-label inline-flex items-center gap-2 ${tones[tone]}`}><span className="h-1.5 w-1.5 rounded-full bg-current" />{children}</span>
}
