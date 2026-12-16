import { Link } from '@tanstack/react-router'
import { ArrowUpRight, Download, Github } from 'lucide-react'
import ThemeToggle from '#/components/ThemeToggle'
import { EXTERNAL_LINKS } from '#/lib/constants'

export default function Header() {
  return (
    <header className="sticky top-0 z-40 border-b border-border/80 bg-background/85 backdrop-blur-md">
      <div className="container mx-auto flex max-w-5xl flex-wrap items-center justify-between gap-3 px-4 py-3.5">
        <Link
          to="/"
          className="group inline-flex items-center gap-2.5 rounded-lg text-foreground no-underline"
        >
          <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-primary to-chart-2 text-primary-foreground shadow-sm transition-transform group-hover:scale-105">
            <Download className="h-4.5 w-4.5" aria-hidden="true" />
          </span>
          <span className="flex flex-col leading-tight">
            <span className="font-display text-lg font-bold tracking-tight">
              MediaGrab
            </span>
            <span className="hidden text-[11px] font-medium text-muted-foreground sm:block">
              Universal Link Grabber · Video, Audio, Galleries &amp; Docs
            </span>
          </span>
        </Link>

        <nav
          aria-label="Primary"
          className="flex flex-wrap items-center gap-1 sm:gap-2"
        >
          <a
            href="/#features"
            className="rounded-lg px-2.5 py-1.5 text-sm font-medium text-muted-foreground transition hover:bg-accent hover:text-foreground"
          >
            Features
          </a>
          <Link
            to="/privacy"
            className="rounded-lg px-2.5 py-1.5 text-sm font-medium text-muted-foreground transition hover:bg-accent hover:text-foreground [&.active]:bg-accent [&.active]:text-foreground"
          >
            Privacy
          </Link>
          <a
            href={EXTERNAL_LINKS.project}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1 rounded-lg px-2.5 py-1.5 text-sm font-medium text-muted-foreground transition hover:bg-accent hover:text-foreground"
          >
            <span>Project</span>
            <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
            <span className="sr-only">(opens in a new tab)</span>
          </a>
          <a
            href={EXTERNAL_LINKS.github}
            target="_blank"
            rel="noopener noreferrer"
            aria-label="MediaGrab on GitHub (opens in a new tab)"
            title="View source on GitHub"
            className="inline-flex h-9 items-center gap-1.5 rounded-full border border-border bg-card/80 px-3 text-xs font-semibold text-foreground shadow-xs transition hover:border-primary/40 hover:bg-accent"
          >
            <Github className="h-3.5 w-3.5" aria-hidden="true" />
            <span className="hidden sm:inline">GitHub</span>
          </a>
          <ThemeToggle />
        </nav>
      </div>
    </header>
  )
}
