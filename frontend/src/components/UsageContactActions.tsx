import { useEffect, useRef, useState } from 'react'
import { EXTERNAL_LINKS } from '#/lib/constants'
import { cn } from '#/lib/utils'
import { ArrowUpRight, Check, Copy, Mail } from 'lucide-react'

interface UsageContactActionsProps {
  className?: string
  compact?: boolean
}

export function UsageContactActions({
  className,
  compact = false,
}: UsageContactActionsProps) {
  const [copied, setCopied] = useState(false)
  const [copyFailed, setCopyFailed] = useState(false)
  const timerRef = useRef<number | null>(null)

  useEffect(() => {
    return () => {
      if (timerRef.current !== null) {
        window.clearTimeout(timerRef.current)
      }
    }
  }, [])

  const handleCopyEmail = async () => {
    let success = false
    if (navigator.clipboard?.writeText) {
      try {
        await navigator.clipboard.writeText(EXTERNAL_LINKS.email)
        success = true
      } catch {
        success = false
      }
    }

    if (!success) {
      try {
        const textarea = document.createElement('textarea')
        textarea.value = EXTERNAL_LINKS.email
        textarea.setAttribute('readonly', '')
        textarea.style.position = 'fixed'
        textarea.style.opacity = '0'
        document.body.appendChild(textarea)
        textarea.select()
        success = document.execCommand('copy')
        document.body.removeChild(textarea)
      } catch {
        success = false
      }
    }

    if (timerRef.current !== null) {
      window.clearTimeout(timerRef.current)
    }
    setCopied(success)
    setCopyFailed(!success)
    timerRef.current = window.setTimeout(() => {
      setCopied(false)
      setCopyFailed(false)
    }, 2500)
  }

  const buttonClasses = cn(
    'inline-flex min-h-10 w-full items-center justify-center gap-1.5 rounded-xl border border-border bg-card px-3.5 py-2 text-xs font-semibold text-foreground transition hover:border-primary/40 hover:bg-accent sm:w-auto',
    compact && 'min-h-9 px-3 py-1.5',
  )

  return (
    <div className={cn('flex flex-col gap-2 sm:flex-row sm:flex-wrap', className)}>
      <a
        href={EXTERNAL_LINKS.x}
        target="_blank"
        rel="noopener noreferrer"
        className={buttonClasses}
      >
        <span>Reach out on X ({EXTERNAL_LINKS.xHandle})</span>
        <ArrowUpRight className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
      </a>

      <button
        type="button"
        onClick={handleCopyEmail}
        aria-live="polite"
        title="Click to copy email address"
        className={cn(
          buttonClasses,
          copied && 'border-emerald-500/40 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300',
        )}
      >
        {copied ? (
          <>
            <Check className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
            <span>Copied {EXTERNAL_LINKS.email}</span>
          </>
        ) : (
          <>
            <Mail className="h-3.5 w-3.5 shrink-0 text-primary" aria-hidden="true" />
            <span>
              {copyFailed
                ? `Copy: ${EXTERNAL_LINKS.email}`
                : EXTERNAL_LINKS.email}
            </span>
            <Copy className="h-3 w-3 shrink-0 text-muted-foreground" aria-hidden="true" />
          </>
        )}
      </button>
    </div>
  )
}
