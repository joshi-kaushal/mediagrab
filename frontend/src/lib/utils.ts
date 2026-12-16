import { clsx, type ClassValue } from 'clsx'
import { twMerge } from 'tailwind-merge'

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

export function isValidUrl(value: string): boolean {
  try {
    const parsed = new URL(value)
    return parsed.protocol === 'http:' || parsed.protocol === 'https:'
  } catch {
    return false
  }
}

export function detectUrlSource(value: string): string | null {
  if (!value.trim()) return null
  const lower = value.toLowerCase()
  if (lower.includes('youtube.com') || lower.includes('youtu.be')) return 'youtube'
  if (
    lower.includes('spotify.com') ||
    lower.includes('spotify.link') ||
    lower.includes('spoti.fi')
  ) {
    return 'spotify'
  }
  if (lower.includes('soundcloud.com')) return 'soundcloud'
  if (lower.includes('instagram.com')) return 'instagram'
  if (lower.includes('twitter.com') || lower.includes('x.com/')) return 'twitter'
  if (lower.includes('reddit.com') || lower.includes('redd.it')) return 'reddit'
  if (lower.includes('tiktok.com')) return 'tiktok'
  if (lower.includes('twitch.tv')) return 'twitch'
  if (lower.includes('vimeo.com')) return 'vimeo'
  if (lower.includes('imgur.com')) return 'imgur'
  if (
    lower.endsWith('.xml') ||
    lower.endsWith('.rss') ||
    lower.includes('/feed') ||
    lower.includes('/rss')
  ) {
    return 'podcast'
  }
  return null
}

export interface DebouncedFn<A extends unknown[]> {
  (...args: A): void
  cancel: () => void
}

export function debounce<A extends unknown[]>(
  fn: (...args: A) => void,
  delay: number,
): DebouncedFn<A> {
  let timer: ReturnType<typeof setTimeout> | undefined
  const debounced = (...args: A) => {
    if (timer) {
      clearTimeout(timer)
    }
    timer = setTimeout(() => {
      timer = undefined
      fn(...args)
    }, delay)
  }
  debounced.cancel = () => {
    if (timer) {
      clearTimeout(timer)
      timer = undefined
    }
  }
  return debounced
}
