export const CARD =
  'pointer-events-auto rounded-card border border-line bg-surface/90 shadow-card backdrop-blur'

export const BUTTON =
  'min-h-11 cursor-pointer rounded-full border border-line px-5 text-sm font-bold disabled:cursor-default disabled:opacity-40'

export const PRIMARY = `${BUTTON} border-accent bg-accent text-on-accent`

export const meters = (value_m: number) => `${Math.round(value_m)} m`
