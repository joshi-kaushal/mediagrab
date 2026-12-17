import { useMemo, useState } from 'react'
import { Link, createFileRoute } from '@tanstack/react-router'
import { UrlInput } from '#/components/UrlInput'
import { MediaPreview } from '#/components/MediaPreview'
import { DownloadOptions } from '#/components/DownloadOptions'
import { ProgressCard } from '#/components/ProgressCard'
import { UsageContactActions } from '#/components/UsageContactActions'
import { useMediaInfo } from '#/hooks/useMediaInfo'
import { useDownload } from '#/hooks/useDownload'
import { EXTERNAL_LINKS, SHOWCASE_CATEGORIES } from '#/lib/constants'
import { cn, debounce, isValidUrl } from '#/lib/utils'
import {
  Activity,
  AlertCircle,
  Archive,
  ArrowUpRight,
  ChevronDown,
  Code2,
  Cpu,
  FileText,
  Github,
  Globe,
  Images,
  Music,
  ShieldCheck,
  Sparkles,
  Trash2,
  Youtube,
} from 'lucide-react'

export const Route = createFileRoute('/')({ component: App })

const FEATURES = [
  {
    icon: Globe,
    title: '1,000+ Sites & Any Link',
    description:
      'Works with YouTube, X/Twitter, Reddit, Instagram, TikTok, Spotify, SoundCloud, Podcasts, image galleries, and blog articles.',
  },
  {
    icon: Activity,
    title: 'Real-Time SSE Progress',
    description:
      'Live download percentage, transfer speed, and ETA streamed over Server-Sent Events without polling.',
  },
  {
    icon: Archive,
    title: 'Streaming ZIP Archives',
    description:
      'Playlists, albums, podcast feeds, and multi-image galleries are streamed as chunked ZIP archives.',
  },
  {
    icon: Cpu,
    title: 'Audio, Video, Images & Docs',
    description:
      'Grab MP3, M4A, FLAC, MP4 video, original photos, or clean Markdown/HTML articles.',
  },
  {
    icon: Trash2,
    title: 'Automatic Cleanup',
    description:
      'Single files and ZIPs are deleted right after delivery, and uncollected jobs expire after 30 minutes.',
  },
  {
    icon: Code2,
    title: 'Open Source & Self-Hostable',
    description:
      'Single Docker container powered by FastAPI, yt-dlp, gallery-dl, trafilatura, ffmpeg, Deno, and React.',
  },
] as const

const STEPS = [
  {
    step: '01',
    title: 'Paste any URL',
    description:
      'Drop in a video, song, playlist, podcast RSS feed, social photo post, direct file, or web article.',
  },
  {
    step: '02',
    title: 'Pick format & mode',
    description:
      'MediaGrab detects what the link contains and surfaces audio, video, gallery, or article export options.',
  },
  {
    step: '03',
    title: 'Stream & save',
    description:
      'Watch live progress via SSE. Your browser saves the file or ZIP automatically when processing finishes.',
  },
] as const

const FAQS: Array<{
  q: string
  a: string
  includeContact?: boolean
}> = [
  {
    q: 'What types of links does MediaGrab support?',
    a: 'Videos and audio from 1,000+ yt-dlp sites (YouTube, X/Twitter, Reddit, Instagram Reels, TikTok, Twitch, Vimeo, SoundCloud), Spotify tracks/playlists, Podcast RSS feeds, image galleries (Instagram, Reddit, X, Imgur), direct media/PDF files, and readable web articles (exported as Markdown, HTML, or TXT).',
  },
  {
    q: 'Are my URLs or downloaded files saved on the server?',
    a: 'No. Single files are deleted immediately after transfer, playlist/gallery ZIPs are deleted as soon as streaming completes, and any uncollected temp files are purged automatically after 30 minutes.',
  },
  {
    q: 'How are playlists, galleries, and podcast feeds handled?',
    a: 'Multi-item collections—playlists, Spotify albums, and podcast feeds (capped at 20 tracks per download)—plus multi-photo galleries are packaged into a single streaming ZIP download.',
  },
  {
    q: 'Is there a daily usage limit?',
    a: 'To keep server costs sustainable and ad-free, downloads are capped at 10 per day per visitor (tracked only via an in-memory daily salted IP hash) and playlists at 20 tracks. Need higher limits? Reach out on X or copy my email below.',
    includeContact: true,
  },
  {
    q: 'Can I inspect the code or host my own instance?',
    a: 'Yes—MediaGrab is open source on GitHub and ships with a single multi-stage Dockerfile for local Docker or Railway deployment.',
  },
]

const CATEGORY_ICONS = {
  video: Youtube,
  music: Music,
  gallery: Images,
  article: FileText,
} as const

function App() {
  const [url, setUrl] = useState('')
  const [activeUrl, setActiveUrl] = useState('')

  const debouncedLookup = useMemo(
    () =>
      debounce((value: string) => {
        if (isValidUrl(value)) {
          setActiveUrl(value)
        }
      }, 650),
    [],
  )

  const {
    data: mediaInfo,
    loading: loadingInfo,
    error: infoError,
  } = useMediaInfo(activeUrl)

  const {
    status,
    isDownloading,
    error: downloadError,
    isRateLimited,
    quota,
    startDownload,
    cancel,
    reset,
  } = useDownload()

  const handleUrlSubmit = (newUrl: string) => {
    debouncedLookup.cancel()
    setUrl(newUrl)
    setActiveUrl(newUrl)
    reset()
  }

  const handleUrlChange = (newUrl: string) => {
    setUrl(newUrl)
    if (!newUrl.trim()) {
      debouncedLookup.cancel()
      setActiveUrl('')
      reset()
      return
    }
    if (newUrl !== url) {
      reset()
    }
    debouncedLookup(newUrl.trim())
  }

  return (
    <main id="main-content" className="flex-1">
      {/* Hero + Workbench */}
      <section className="container mx-auto max-w-5xl px-4 pt-7 pb-10 sm:pt-14 sm:pb-16">
        <div className="mx-auto max-w-3xl text-center">
          <div className="mb-3.5 inline-flex max-w-full flex-wrap items-center justify-center gap-1.5 rounded-full border border-primary/25 bg-primary/10 px-3 py-1 text-center text-[11px] font-semibold text-primary sm:mb-4 sm:gap-2 sm:px-3.5 sm:text-xs">
            <Sparkles className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
            <span>Universal Link Grabber · Video, Audio, Galleries &amp; Articles</span>
          </div>

          <h1 className="font-display text-2xl font-bold leading-tight tracking-tight text-foreground sm:text-5xl">
            Grab media, galleries &amp; articles from{' '}
            <span className="bg-gradient-to-r from-primary to-chart-2 bg-clip-text text-transparent">
              almost any link
            </span>
          </h1>

          <p className="mx-auto mt-3 max-w-2xl text-sm leading-relaxed text-muted-foreground sm:mt-4 sm:text-lg">
            Paste a link from YouTube, X, Reddit, Instagram, Spotify, SoundCloud,
            Podcasts, or any article—choose your format and download cleanly.
          </p>
        </div>

        {/* Interactive Downloader Card */}
        <div className="mx-auto mt-6 max-w-3xl rounded-2xl border border-border/90 bg-card/85 p-3.5 shadow-lg shadow-primary/5 backdrop-blur-sm sm:mt-8 sm:p-6">
          <UrlInput
            onSubmit={handleUrlSubmit}
            onChange={handleUrlChange}
            isLoading={loadingInfo}
            source={mediaInfo?.source}
            sourceLabel={mediaInfo?.source_label}
          />

          {/* Loading State */}
          {loadingInfo && (
            <div
              role="status"
              aria-live="polite"
              className="mt-5 rounded-xl border border-border/70 bg-muted/50 px-4 py-3 text-center text-sm text-muted-foreground"
            >
              Inspecting URL and detecting available formats...
            </div>
          )}

          {/* Info Error State */}
          {infoError && (
            <div
              role="alert"
              className="mt-5 flex items-start gap-2.5 rounded-xl border border-destructive/30 bg-destructive/10 p-3.5 text-sm text-destructive sm:p-4"
            >
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
              <span className="min-w-0 break-words">{infoError}</span>
            </div>
          )}

          {/* Media Preview & Options */}
          {mediaInfo && !isDownloading && !status && (
            <div className="mt-6 space-y-5">
              <MediaPreview media={mediaInfo} />
              <DownloadOptions
                url={url || activeUrl}
                media={mediaInfo}
                onDownload={startDownload}
                isDownloading={isDownloading}
                maxPlaylistTracks={quota?.max_playlist_tracks}
              />
            </div>
          )}

          {/* Download Progress */}
          {status && (
            <div className="mt-6">
              <ProgressCard status={status} onCancel={cancel} onReset={reset} />
            </div>
          )}

          {/* Daily Limit Reached / Contact Prompt */}
          {(isRateLimited || quota?.remaining === 0) && !status && (
            <div
              role="alert"
              className="mt-5 space-y-3 rounded-xl border border-amber-500/35 bg-amber-500/10 p-4 text-sm"
            >
              <div className="flex items-start gap-2.5 text-amber-900 dark:text-amber-200">
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
                <div className="min-w-0 space-y-1">
                  <p className="font-semibold">
                    {downloadError ||
                      `Daily free limit of ${quota?.limit ?? 10} downloads reached.`}
                  </p>
                  <p className="text-xs leading-relaxed opacity-90 sm:text-sm">
                    Need more usage or higher limits? Shoot an email or drop a
                    message on X:
                  </p>
                </div>
              </div>
              <UsageContactActions />
            </div>
          )}

          {/* Download Error */}
          {downloadError && !isRateLimited && !status && (
            <div
              role="alert"
              className="mt-5 flex items-start gap-2.5 rounded-xl border border-destructive/30 bg-destructive/10 p-3.5 text-sm text-destructive sm:p-4"
            >
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
              <span className="min-w-0 break-words">{downloadError}</span>
            </div>
          )}

          {/* Subtle Daily Quota Status */}
          {quota && quota.limit > 0 && quota.remaining > 0 && (
            <p className="mt-4 text-center text-xs text-muted-foreground">
              Free daily allowance:{' '}
              <span className="font-mono font-semibold text-foreground">
                {quota.remaining}/{quota.limit}
              </span>{' '}
              downloads remaining · up to {quota.max_playlist_tracks} tracks per
              playlist
            </p>
          )}
        </div>
      </section>

      {/* Supported Categories */}
      <section
        id="platforms"
        aria-labelledby="platforms-heading"
        className="border-t border-border/70 bg-card/35 py-10 sm:py-14"
      >
        <div className="container mx-auto max-w-5xl px-4">
          <div className="mb-8 flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
            <div>
              <h2
                id="platforms-heading"
                className="font-display text-2xl font-bold tracking-tight sm:text-3xl"
              >
                One input, every format
              </h2>
              <p className="mt-1 text-sm text-muted-foreground">
                Smart detection routes each URL to the right extractor automatically.
              </p>
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {SHOWCASE_CATEGORIES.map((item) => {
              const Icon = CATEGORY_ICONS[item.id]
              return (
                <div
                  key={item.id}
                  className="flex flex-col justify-between rounded-2xl border border-border/80 bg-card p-5 shadow-xs transition hover:border-primary/40"
                >
                  <div>
                    <span
                      className={cn(
                        'inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-semibold',
                        item.badgeClass,
                      )}
                    >
                      <Icon className="h-3.5 w-3.5" aria-hidden="true" />
                      <span>{item.label}</span>
                    </span>
                    <p className="mt-3 text-sm leading-relaxed text-muted-foreground">
                      {item.summary}
                    </p>
                  </div>
                  <p className="mt-4 truncate rounded-lg bg-muted/70 px-2.5 py-1.5 font-mono text-[11px] text-muted-foreground">
                    {item.example}
                  </p>
                </div>
              )
            })}
          </div>
        </div>
      </section>

      {/* Features */}
      <section
        id="features"
        aria-labelledby="features-heading"
        className="border-t border-border/70 py-10 sm:py-14"
      >
        <div className="container mx-auto max-w-5xl px-4">
          <div className="max-w-2xl">
            <h2
              id="features-heading"
              className="font-display text-2xl font-bold tracking-tight sm:text-3xl"
            >
              Built for speed, clarity &amp; privacy
            </h2>
            <p className="mt-2 text-sm leading-relaxed text-muted-foreground sm:text-base">
              No bloated ad-filled download pages—just one clean universal grabber
              wired to fast server-side pipelines.
            </p>
          </div>

          <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {FEATURES.map((feature) => {
              const Icon = feature.icon
              return (
                <div
                  key={feature.title}
                  className="rounded-2xl border border-border/80 bg-card/90 p-5 shadow-xs"
                >
                  <div className="mb-3.5 inline-flex h-10 w-10 items-center justify-center rounded-xl bg-primary/12 text-primary">
                    <Icon className="h-5 w-5" aria-hidden="true" />
                  </div>
                  <h3 className="font-display text-base font-bold text-foreground">
                    {feature.title}
                  </h3>
                  <p className="mt-1.5 text-sm leading-relaxed text-muted-foreground">
                    {feature.description}
                  </p>
                </div>
              )
            })}
          </div>
        </div>
      </section>

      {/* How It Works */}
      <section
        id="how-it-works"
        aria-labelledby="how-heading"
        className="border-t border-border/70 bg-card/35 py-10 sm:py-14"
      >
        <div className="container mx-auto max-w-5xl px-4">
          <h2
            id="how-heading"
            className="font-display text-2xl font-bold tracking-tight sm:text-3xl"
          >
            How it works
          </h2>
          <div className="mt-8 grid gap-4 md:grid-cols-3">
            {STEPS.map((item) => (
              <div
                key={item.step}
                className="rounded-2xl border border-border/80 bg-card p-5 shadow-xs"
              >
                <span className="font-mono text-xs font-semibold text-primary">
                  STEP {item.step}
                </span>
                <h3 className="mt-2 font-display text-base font-bold">
                  {item.title}
                </h3>
                <p className="mt-1.5 text-sm leading-relaxed text-muted-foreground">
                  {item.description}
                </p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* FAQ + Project & Privacy Callout */}
      <section
        id="faq"
        aria-labelledby="faq-heading"
        className="border-t border-border/70 py-10 sm:py-14"
      >
        <div className="container mx-auto max-w-5xl px-4">
          <div className="grid gap-8 lg:grid-cols-5 lg:gap-10">
            <div className="space-y-4 lg:col-span-2">
              <h2
                id="faq-heading"
                className="font-display text-2xl font-bold tracking-tight sm:text-3xl"
              >
                Frequently asked questions
              </h2>
              <p className="text-sm leading-relaxed text-muted-foreground">
                Have questions about privacy, retention, or running MediaGrab
                yourself? Check our{' '}
                <Link
                  to="/privacy"
                  className="font-medium text-primary underline underline-offset-4"
                >
                  Privacy Policy
                </Link>{' '}
                or explore the source code.
              </p>

              <div className="flex flex-col gap-2.5 pt-2 sm:flex-row sm:flex-wrap">
                <a
                  href={EXTERNAL_LINKS.github}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex min-h-11 w-full items-center justify-center gap-1.5 rounded-xl border border-border bg-card px-3.5 py-2 text-xs font-semibold text-foreground transition hover:border-primary/40 hover:bg-accent sm:w-auto"
                >
                  <Github className="h-4 w-4 shrink-0" aria-hidden="true" />
                  <span>joshi-kaushal/mediagrab</span>
                  <ArrowUpRight className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                </a>
                <a
                  href={EXTERNAL_LINKS.project}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex min-h-11 w-full items-center justify-center gap-1.5 rounded-xl border border-border bg-card px-3.5 py-2 text-xs font-semibold text-foreground transition hover:border-primary/40 hover:bg-accent sm:w-auto"
                >
                  <ShieldCheck className="h-4 w-4 shrink-0 text-primary" aria-hidden="true" />
                  <span className="break-all sm:break-normal">kaushaljoshi.life/projects/mediagrab</span>
                  <ArrowUpRight className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                </a>
              </div>
            </div>

            <div className="space-y-3 lg:col-span-3">
              {FAQS.map((item) => (
                <details
                  key={item.q}
                  className="group rounded-2xl border border-border/80 bg-card px-4 py-3.5 shadow-xs sm:px-5 sm:py-4"
                >
                  <summary className="flex cursor-pointer list-none items-center justify-between gap-3 font-display text-sm font-semibold text-foreground sm:text-base [&::-webkit-details-marker]:hidden">
                    <span>{item.q}</span>
                    <ChevronDown
                      className="h-4 w-4 shrink-0 text-muted-foreground transition-transform group-open:rotate-180"
                      aria-hidden="true"
                    />
                  </summary>
                  <p className="mt-3 text-sm leading-relaxed text-muted-foreground">
                    {item.a}
                  </p>
                  {item.includeContact && (
                    <UsageContactActions compact className="mt-3" />
                  )}
                </details>
              ))}
            </div>
          </div>
        </div>
      </section>
    </main>
  )
}
