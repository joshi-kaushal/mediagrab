export const EXTERNAL_LINKS = {
  github: 'https://github.com/joshi-kaushal/mediagrab',
  project: 'https://kaushaljoshi.life/projects/mediagrab',
  projects: 'https://kaushaljoshi.life/projects',
  site: 'https://kaushaljoshi.life',
  x: 'https://x.com/clumsy_coder',
  xHandle: '@clumsy_coder',
  email: '7joshikaushal@gmail.com',
} as const

export const DEFAULT_MAX_PLAYLIST_TRACKS = 20

export interface PlatformDisplay {
  id: string
  label: string
  badgeClass: string
}

const DEFAULT_BADGE_CLASS =
  'bg-primary/10 text-primary border-primary/25 dark:bg-primary/15 dark:text-primary dark:border-primary/30'

export const PLATFORM_STYLES: Record<string, PlatformDisplay> = {
  youtube: {
    id: 'youtube',
    label: 'YouTube',
    badgeClass:
      'bg-red-500/10 text-red-700 border-red-500/25 dark:bg-red-500/15 dark:text-red-300 dark:border-red-400/25',
  },
  spotify: {
    id: 'spotify',
    label: 'Spotify',
    badgeClass:
      'bg-emerald-500/10 text-emerald-700 border-emerald-500/25 dark:bg-emerald-500/15 dark:text-emerald-300 dark:border-emerald-400/25',
  },
  soundcloud: {
    id: 'soundcloud',
    label: 'SoundCloud',
    badgeClass:
      'bg-orange-500/10 text-orange-700 border-orange-500/25 dark:bg-orange-500/15 dark:text-orange-300 dark:border-orange-400/25',
  },
  podcast: {
    id: 'podcast',
    label: 'Podcast RSS',
    badgeClass:
      'bg-violet-500/10 text-violet-700 border-violet-500/25 dark:bg-violet-500/15 dark:text-violet-300 dark:border-violet-400/25',
  },
  instagram: {
    id: 'instagram',
    label: 'Instagram',
    badgeClass:
      'bg-pink-500/10 text-pink-700 border-pink-500/25 dark:bg-pink-500/15 dark:text-pink-300 dark:border-pink-400/25',
  },
  twitter: {
    id: 'twitter',
    label: 'X (Twitter)',
    badgeClass:
      'bg-sky-500/10 text-sky-700 border-sky-500/25 dark:bg-sky-500/15 dark:text-sky-300 dark:border-sky-400/25',
  },
  reddit: {
    id: 'reddit',
    label: 'Reddit',
    badgeClass:
      'bg-orange-500/10 text-orange-700 border-orange-500/25 dark:bg-orange-500/15 dark:text-orange-300 dark:border-orange-400/25',
  },
  tiktok: {
    id: 'tiktok',
    label: 'TikTok',
    badgeClass:
      'bg-cyan-500/10 text-cyan-700 border-cyan-500/25 dark:bg-cyan-500/15 dark:text-cyan-300 dark:border-cyan-400/25',
  },
  article: {
    id: 'article',
    label: 'Web Article',
    badgeClass:
      'bg-amber-500/10 text-amber-800 border-amber-500/25 dark:bg-amber-500/15 dark:text-amber-300 dark:border-amber-400/25',
  },
  direct: {
    id: 'direct',
    label: 'Direct File',
    badgeClass: DEFAULT_BADGE_CLASS,
  },
}

export function getPlatformDisplay(
  source: string,
  customLabel?: string | null,
): PlatformDisplay {
  const known = PLATFORM_STYLES[source]
  if (known) {
    return customLabel ? { ...known, label: customLabel } : known
  }
  const label =
    customLabel ||
    source.charAt(0).toUpperCase() + source.slice(1).replace(/_/g, ' ')
  return {
    id: source,
    label,
    badgeClass: DEFAULT_BADGE_CLASS,
  }
}

export const SHOWCASE_CATEGORIES = [
  {
    id: 'video',
    label: '1,000+ Video Sites',
    badgeClass: PLATFORM_STYLES.youtube.badgeClass,
    summary:
      'YouTube, X/Twitter, Reddit, Instagram Reels, TikTok, Twitch, Vimeo & direct MP4/HLS streams.',
    example: 'youtube.com/watch?v=... or x.com/.../status/...',
  },
  {
    id: 'music',
    label: 'Music & Podcasts',
    badgeClass: PLATFORM_STYLES.spotify.badgeClass,
    summary:
      'Spotify tracks & playlists, SoundCloud, Bandcamp, and Podcast RSS feeds with ID3 tags.',
    example: 'open.spotify.com/track/... or feeds.acast.com/...',
  },
  {
    id: 'gallery',
    label: 'Image Galleries',
    badgeClass: PLATFORM_STYLES.instagram.badgeClass,
    summary:
      'Instagram carousels, Reddit image albums, X photo posts, Imgur & Wikimedia Commons as ZIP.',
    example: 'instagram.com/p/... or reddit.com/r/.../comments/...',
  },
  {
    id: 'article',
    label: 'Articles & Direct Files',
    badgeClass: PLATFORM_STYLES.article.badgeClass,
    summary:
      'Clean Markdown (with frontmatter), standalone readable HTML, TXT, or direct PDFs & images.',
    example: 'Any blog post, docs page, image, or .pdf URL',
  },
] as const
