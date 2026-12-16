import { useId, useState } from 'react'
import { Button } from '#/components/ui/button'
import type { MediaSource } from '#/lib/api'
import { getPlatformDisplay } from '#/lib/constants'
import { cn, detectUrlSource } from '#/lib/utils'
import {
  ClipboardPaste,
  Globe,
  Loader2,
  Music,
  Podcast,
  Radio,
  Search,
  X,
  Youtube,
} from 'lucide-react'

interface UrlInputProps {
  onSubmit: (url: string) => void
  onChange?: (url: string) => void
  isLoading?: boolean
  source?: MediaSource | null
  sourceLabel?: string | null
}

function getSourceIcon(source: string) {
  switch (source) {
    case 'youtube':
      return <Youtube className="h-3.5 w-3.5" aria-hidden="true" />
    case 'spotify':
      return <Music className="h-3.5 w-3.5" aria-hidden="true" />
    case 'soundcloud':
      return <Radio className="h-3.5 w-3.5" aria-hidden="true" />
    case 'podcast':
      return <Podcast className="h-3.5 w-3.5" aria-hidden="true" />
    default:
      return <Globe className="h-3.5 w-3.5" aria-hidden="true" />
  }
}

export function UrlInput({
  onSubmit,
  onChange,
  isLoading,
  source,
  sourceLabel,
}: UrlInputProps) {
  const [url, setUrl] = useState('')
  const [clipboardError, setClipboardError] = useState(false)
  const inputId = useId()
  const hintId = useId()

  const activeSource = source ?? detectUrlSource(url)
  const badge = activeSource
    ? getPlatformDisplay(activeSource, source ? sourceLabel : undefined)
    : null

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    const trimmed = url.trim()
    if (trimmed) {
      onSubmit(trimmed)
    }
  }

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const newUrl = e.target.value
    setUrl(newUrl)
    setClipboardError(false)
    onChange?.(newUrl)
  }

  const handleClear = () => {
    setUrl('')
    setClipboardError(false)
    onChange?.('')
  }

  const handlePaste = async () => {
    if (!navigator.clipboard?.readText) {
      setClipboardError(true)
      return
    }
    try {
      const text = (await navigator.clipboard.readText()).trim()
      if (text) {
        setUrl(text)
        setClipboardError(false)
        onChange?.(text)
      }
    } catch {
      setClipboardError(true)
    }
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="w-full"
      aria-label="Universal link lookup"
    >
      <label htmlFor={inputId} className="sr-only">
        Any URL (video, music, podcast, image gallery, article, or direct file)
      </label>

      <div className="flex flex-col gap-2.5 sm:flex-row">
        <div
          className={cn(
            'flex min-h-12 min-w-0 flex-1 items-center gap-1.5 rounded-xl border border-input bg-card px-3 shadow-xs transition sm:gap-2 sm:px-3.5',
            'focus-within:border-primary focus-within:ring-3 focus-within:ring-ring/25',
            isLoading && 'opacity-80',
          )}
        >
          <input
            id={inputId}
            type="url"
            inputMode="url"
            autoComplete="off"
            spellCheck={false}
            placeholder="Paste any link — video, music, podcast, gallery, or article..."
            value={url}
            onChange={handleChange}
            disabled={isLoading}
            aria-describedby={hintId}
            className="min-w-0 flex-1 bg-transparent py-2.5 text-base text-foreground placeholder:text-sm placeholder:text-muted-foreground focus:outline-none disabled:cursor-not-allowed sm:placeholder:text-base"
          />

          {badge && (
            <span
              className={cn(
                'hidden shrink-0 items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-semibold sm:inline-flex',
                badge.badgeClass,
              )}
            >
              {getSourceIcon(badge.id)}
              <span>{badge.label}</span>
            </span>
          )}

          {url ? (
            <button
              type="button"
              onClick={handleClear}
              disabled={isLoading}
              aria-label="Clear URL"
              title="Clear URL"
              className="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-lg text-muted-foreground transition hover:bg-muted hover:text-foreground disabled:opacity-50"
            >
              <X className="h-4 w-4" aria-hidden="true" />
            </button>
          ) : (
            <button
              type="button"
              onClick={handlePaste}
              disabled={isLoading}
              aria-label="Paste URL from clipboard"
              title="Paste URL from clipboard"
              className="inline-flex h-9 shrink-0 items-center gap-1.5 rounded-lg px-2.5 text-xs font-medium text-muted-foreground transition hover:bg-muted hover:text-foreground disabled:opacity-50"
            >
              <ClipboardPaste className="h-4 w-4" aria-hidden="true" />
              <span>Paste</span>
            </button>
          )}
        </div>

        <Button
          type="submit"
          disabled={!url.trim() || isLoading}
          className="h-12 w-full rounded-xl px-6 text-sm font-semibold shadow-sm sm:w-auto"
        >
          {isLoading ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
              <span>Analyzing...</span>
            </>
          ) : (
            <>
              <Search className="h-4 w-4" aria-hidden="true" />
              <span>Grab Info</span>
            </>
          )}
        </Button>
      </div>

      {badge && (
        <div className="mt-2 flex sm:hidden">
          <span
            className={cn(
              'inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-semibold',
              badge.badgeClass,
            )}
          >
            {getSourceIcon(badge.id)}
            <span>Detected: {badge.label}</span>
          </span>
        </div>
      )}

      <div
        id={hintId}
        className="mt-2.5 flex flex-wrap items-center justify-between gap-2 text-xs text-muted-foreground"
      >
        <span>
          Works with YouTube, Spotify, X, Reddit, Instagram, TikTok, SoundCloud,
          Podcasts, image galleries &amp; web articles.
        </span>
        {clipboardError && (
          <span className="font-medium text-warm" role="status">
            Clipboard access blocked—paste directly with Ctrl+V / Cmd+V.
          </span>
        )}
      </div>
    </form>
  )
}
