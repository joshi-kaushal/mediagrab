import type { MediaSource } from '#/lib/api'

export const EXTERNAL_LINKS = {
  github: 'https://github.com/joshi-kaushal/mediagrab',
  project: 'https://kaushaljoshi.life/projects/mediagrab',
} as const

export interface PlatformMeta {
  id: MediaSource
  label: string
  badgeClass: string
  audioOnly: boolean
  summary: string
  example: string
}

export const PLATFORM_META: Record<MediaSource, PlatformMeta> = {
  youtube: {
    id: 'youtube',
    label: 'YouTube',
    badgeClass:
      'bg-red-500/10 text-red-700 border-red-500/25 dark:bg-red-500/15 dark:text-red-300 dark:border-red-400/25',
    audioOnly: false,
    summary: 'Single videos, shorts & full playlists up to 1080p MP4 or MP3/M4A/FLAC.',
    example: 'youtube.com/watch?v=... or playlist?list=...',
  },
  spotify: {
    id: 'spotify',
    label: 'Spotify',
    badgeClass:
      'bg-emerald-500/10 text-emerald-700 border-emerald-500/25 dark:bg-emerald-500/15 dark:text-emerald-300 dark:border-emerald-400/25',
    audioOnly: true,
    summary: 'Tracks, albums & public playlists matched and tagged in MP3, M4A, or FLAC.',
    example: 'open.spotify.com/track/... or /playlist/...',
  },
  soundcloud: {
    id: 'soundcloud',
    label: 'SoundCloud',
    badgeClass:
      'bg-orange-500/10 text-orange-700 border-orange-500/25 dark:bg-orange-500/15 dark:text-orange-300 dark:border-orange-400/25',
    audioOnly: false,
    summary: 'Tracks, DJ mixes & sets exported individually or bundled as a ZIP.',
    example: 'soundcloud.com/artist/track or /sets/...',
  },
  podcast: {
    id: 'podcast',
    label: 'Podcast RSS',
    badgeClass:
      'bg-violet-500/10 text-violet-700 border-violet-500/25 dark:bg-violet-500/15 dark:text-violet-300 dark:border-violet-400/25',
    audioOnly: true,
    summary: 'Any RSS/XML feed—downloads up to 20 recent episodes with ID3 tags as a ZIP.',
    example: 'https://feeds.example.com/podcast.xml',
  },
}
