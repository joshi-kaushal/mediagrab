import { Link } from '@tanstack/react-router'
import { ArrowUpRight, Download, Github, ShieldCheck } from 'lucide-react'
import { EXTERNAL_LINKS } from '#/lib/constants'

export default function Footer() {
  return (
    <footer className="mt-auto border-t border-border/80 bg-card/50">
      <div className="container mx-auto max-w-5xl px-4 py-8 sm:py-10">
        <div className="grid gap-6 sm:grid-cols-2 sm:gap-8 lg:grid-cols-4">
          <div className="space-y-3 lg:col-span-2">
            <div className="inline-flex items-center gap-2">
              <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-primary text-primary-foreground">
                <Download className="h-3.5 w-3.5" aria-hidden="true" />
              </span>
              <span className="font-display text-base font-bold">MediaGrab</span>
            </div>
            <p className="max-w-md text-sm leading-relaxed text-muted-foreground">
              Open-source media downloader for YouTube, Spotify, SoundCloud, and
              Podcast RSS feeds—with real-time SSE progress and automatic temp-file
              cleanup.
            </p>
            <p className="inline-flex items-center gap-1.5 text-xs text-muted-foreground">
              <ShieldCheck className="h-3.5 w-3.5 text-primary" aria-hidden="true" />
              No accounts, no cookies stored, and no tracking scripts.
            </p>
          </div>

          <div className="space-y-2.5">
            <h2 className="font-display text-xs font-semibold uppercase tracking-wider text-muted-foreground">
              Navigation
            </h2>
            <ul className="space-y-1 text-sm">
              <li>
                <Link
                  to="/"
                  className="inline-flex min-h-9 items-center text-foreground/85 transition hover:text-primary"
                >
                  Downloader
                </Link>
              </li>
              <li>
                <a
                  href="/#features"
                  className="inline-flex min-h-9 items-center text-foreground/85 transition hover:text-primary"
                >
                  Features
                </a>
              </li>
              <li>
                <a
                  href="/#faq"
                  className="inline-flex min-h-9 items-center text-foreground/85 transition hover:text-primary"
                >
                  FAQ
                </a>
              </li>
              <li>
                <Link
                  to="/privacy"
                  className="inline-flex min-h-9 items-center text-foreground/85 transition hover:text-primary"
                >
                  Privacy Policy
                </Link>
              </li>
            </ul>
          </div>

          <div className="space-y-2.5">
            <h2 className="font-display text-xs font-semibold uppercase tracking-wider text-muted-foreground">
              Links
            </h2>
            <ul className="space-y-1 text-sm">
              <li>
                <a
                  href={EXTERNAL_LINKS.github}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex min-h-9 items-center gap-1.5 text-foreground/85 transition hover:text-primary"
                >
                  <Github className="h-3.5 w-3.5" aria-hidden="true" />
                  <span>GitHub Repository</span>
                  <ArrowUpRight className="h-3 w-3" aria-hidden="true" />
                </a>
              </li>
              <li>
                <a
                  href={EXTERNAL_LINKS.project}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex min-h-9 items-center gap-1.5 text-foreground/85 transition hover:text-primary"
                >
                  <span>Project Showcase</span>
                  <ArrowUpRight className="h-3 w-3" aria-hidden="true" />
                </a>
              </li>
              <li>
                <a
                  href={EXTERNAL_LINKS.projects}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex min-h-9 items-center gap-1.5 text-foreground/85 transition hover:text-primary"
                >
                  <span>More Projects</span>
                  <ArrowUpRight className="h-3 w-3" aria-hidden="true" />
                </a>
              </li>
            </ul>
          </div>
        </div>

        <div className="mt-6 flex flex-col gap-3 border-t border-border/70 pt-5 text-xs text-muted-foreground sm:mt-8 sm:flex-row sm:items-center sm:justify-between sm:gap-2 sm:pt-6">
          <p>
            Please respect copyright laws and platform terms—download only content you
            have permission to save.
          </p>
          <p className="font-mono">
            Built by{' '}
            <a
              href={EXTERNAL_LINKS.site}
              target="_blank"
              rel="noopener noreferrer"
              className="underline decoration-primary/50 underline-offset-4 hover:text-foreground"
            >
              Kaushal
            </a>
          </p>
        </div>
      </div>
    </footer>
  )
}
