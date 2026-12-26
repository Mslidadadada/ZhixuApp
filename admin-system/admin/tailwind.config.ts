import type { Config } from 'tailwindcss'

export default {
  content: ['./index.html', './src/**/*.{vue,ts}'],
  prefix: 'tw-',
  corePlugins: { preflight: false },
  theme: {
    extend: {
      colors: {
        desk: '#f2f5f8',
        panel: '#ffffff',
        ink: '#172c41',
        muted: '#506578',
        line: '#d9e2ea',
        navy: '#102639',
        accent: '#14697a',
      },
    },
  },
} satisfies Config
