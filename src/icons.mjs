// Local line drawings used in the static template.
const shapes = {
  info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5m0-9v.3"/>',
  book: '<path d="M12 6c-3-2-6-2-10-1v14q5-2 10 0 5-2 10 0V5q-5-2-10 1Zm0 0v13"/>',
  language: '<circle cx="12" cy="12" r="9.5"/><path d="M2.5 12h19M12 2.5c-5 5-5 14 0 19 5-5 5-14 0-19Z"/>',
  external: '<path d="M5 19 19 5M6.5 5H19v12.5"/>',
  reset: '<path d="M4 4v6h6M4 10a8.2 8.2 0 1 1 .6 6"/>',
  calendar: '<rect x="3" y="5" width="18" height="16" rx="3"/><path d="M3 10h18M8 3v4m8-4v4"/>',
  left: '<path d="m15 5-7 7 7 7"/>',
  right: '<path d="m9 5 7 7-7 7"/>',
  down: '<path d="m5 9 7 7 7-7"/>',
  play: '<path d="M6.5 4.7a1 1 0 0 1 1.5-.8l12 7.3a1 1 0 0 1 0 1.6L8 20.1a1 1 0 0 1-1.5-.8Z" fill="currentColor" stroke="none"/>',
  pause: '<path d="M8 5v14m8-14v14" stroke-width="3.7"/>',
  trend: '<path d="m3 6 7 7 4-4 7 8m-7 0h7v-7"/>',
  download: '<path d="M12 3v12m-5-5 5 5 5-5M4 16v3a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-3"/>',
  table: '<rect x="3" y="4" width="18" height="16" rx="2.5"/><path d="M3 10h18M3 15h18M10 10v10"/>',
  bars: '<path d="M4 20V9m8 11V4m8 16v-7" stroke-width="3"/>',
  clock: '<circle cx="12" cy="12" r="9.5"/><path d="M12 6v6l4 2"/>'
}
export function icon(name) {
  if (!shapes[name]) throw Error(name)
  return `<svg class="icon ${name}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${shapes[name]}</svg>`
}
