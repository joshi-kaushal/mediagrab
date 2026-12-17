import { Link, createFileRoute } from '@tanstack/react-router'
import { EXTERNAL_LINKS } from '#/lib/constants'
import { ArrowLeft, ArrowUpRight, Github, ShieldCheck } from 'lucide-react'

export const Route = createFileRoute('/privacy')({
  component: PrivacyPage,
})

function PrivacyPage() {
  return (
    <main id="main-content" className="flex-1">
      <div className="container mx-auto max-w-3xl px-4 py-8 sm:py-14">
        <Link
          to="/"
          className="mb-5 inline-flex min-h-10 items-center gap-1.5 text-sm font-medium text-muted-foreground transition hover:text-primary sm:mb-6"
        >
          <ArrowLeft className="h-4 w-4" aria-hidden="true" />
          <span>Back to Downloader</span>
        </Link>

        <div className="rounded-2xl border border-border/90 bg-card/95 p-4 shadow-sm sm:p-8">
          <div className="mb-4 inline-flex items-center gap-2 rounded-full border border-primary/25 bg-primary/10 px-3 py-1 text-xs font-semibold text-primary">
            <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
            <span>Privacy Policy</span>
          </div>

          <h1 className="font-display text-2xl font-bold tracking-tight text-foreground sm:text-3xl">
            Privacy &amp; Data Handling
          </h1>
          <p className="mt-2 text-sm text-muted-foreground">
            Plain-language overview of how MediaGrab handles URLs, downloads,
            and browser storage.
          </p>

          <div className="mt-8 space-y-7 text-sm leading-relaxed text-foreground/90 sm:text-base">
            <section className="space-y-2">
              <h2 className="font-display text-lg font-bold text-foreground">
                1. No Accounts, Analytics, or Ad Trackers
              </h2>
              <p className="text-muted-foreground">
                MediaGrab does not require registration, does not set tracking
                cookies, and does not include third-party analytics or ad
                scripts. The only browser storage used is{' '}
                <code className="rounded bg-muted px-1.5 py-0.5 font-mono text-xs text-foreground">
                  localStorage
                </code>{' '}
                for your chosen theme (<code className="font-mono text-xs">light</code>,{' '}
                <code className="font-mono text-xs">dark</code>, or{' '}
                <code className="font-mono text-xs">auto</code>).
              </p>
            </section>

            <section className="space-y-2">
              <h2 className="font-display text-lg font-bold text-foreground">
                2. Temporary Processing &amp; Automatic Deletion
              </h2>
              <p className="text-muted-foreground">
                URLs you submit are processed solely to fetch metadata and
                convert/deliver the requested media. Job progress is held
                in memory only:
              </p>
              <ul className="list-disc space-y-1.5 pl-5 text-muted-foreground">
                <li>
                  Single-file downloads are deleted from the server immediately
                  after the file transfer completes.
                </li>
                <li>
                  Playlist and podcast ZIP archives are streamed in chunks and
                  deleted as soon as streaming finishes.
                </li>
                <li>
                  Any cancelled, errored, or uncollected jobs and temporary
                  files are automatically purged after 30 minutes (configurable
                  via <code className="font-mono text-xs">JOB_TTL_SECONDS</code>).
                </li>
                <li>
                  Daily download limits (10 downloads per day) are tracked in
                  server memory using a one-way daily salted SHA-256 hash of your
                  IP address—raw IPs are never stored or persisted.
                </li>
              </ul>
            </section>

            <section className="space-y-2">
              <h2 className="font-display text-lg font-bold text-foreground">
                3. Third-Party Media Hosts
              </h2>
              <p className="text-muted-foreground">
                When you look up or download a URL, the server connects to the
                platform you requested (YouTube, Spotify, SoundCloud, or the
                podcast RSS host), and your browser loads preview thumbnails
                directly from those hosts. Standard network logs on the hosting
                platform (such as Railway HTTP access logs) may temporarily
                record request timestamps and IP addresses for operational
                reliability.
              </p>
            </section>

            <section className="space-y-2">
              <h2 className="font-display text-lg font-bold text-foreground">
                4. Open Source Verification
              </h2>
              <p className="text-muted-foreground">
                Every part of MediaGrab—from the FastAPI backend to this React
                interface—is open source. You can audit the exact code or run
                your own private instance.
              </p>
              <div className="flex flex-col gap-2.5 pt-2 sm:flex-row sm:flex-wrap sm:gap-3">
                <a
                  href={EXTERNAL_LINKS.github}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex min-h-11 w-full items-center justify-center gap-1.5 rounded-xl border border-border bg-background px-4 py-2.5 text-xs font-semibold text-foreground transition hover:border-primary/40 hover:bg-accent sm:w-auto"
                >
                  <Github className="h-4 w-4" aria-hidden="true" />
                  <span>GitHub Repository</span>
                  <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
                </a>
                <a
                  href={EXTERNAL_LINKS.project}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex min-h-11 w-full items-center justify-center gap-1.5 rounded-xl border border-border bg-background px-4 py-2.5 text-xs font-semibold text-foreground transition hover:border-primary/40 hover:bg-accent sm:w-auto"
                >
                  <span>Project Page</span>
                  <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
                </a>
              </div>
            </section>
          </div>
        </div>
      </div>
    </main>
  )
}
