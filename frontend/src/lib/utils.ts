import { clsx, type ClassValue } from 'clsx'
import { twMerge } from 'tailwind-merge'
import type { MediaSource } from '#/lib/api'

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

export function detectUrlSource(value: string): MediaSource | null {
  if (!value.trim()) return null
  const lower = value.toLowerCase()
  if (lower.includes('youtube.com') || lower.includes('youtu.be')) return 'youtube'
  if (lower.includes('spotify.com')) return 'spotify'
  if (lower.includes('soundcloud.com')) return 'soundcloud'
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

export function debounce<A extends unknown[]>(
  fn: (...args: A) => void,
  delay: number,
): (...args: A) => void {
  let timer: ReturnType<typeof setTimeout> | undefined
  return (...args: A) => {
    if (timer) {
      clearTimeout(timer)
    }
    timer = setTimeout(() => {
      fn(...args)
    }, delay)
  }
}
