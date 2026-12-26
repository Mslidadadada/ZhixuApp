import type { Config } from 'tailwindcss'

export default {
  content: {
    files: ['./index.html', './src/**/*.{vue,ts}'],
    transform: {
      vue: (source) => source.replace(/<style\b[^>]*>[\s\S]*?<\/style>/gi, ''),
    },
  },
  prefix: 'tw-',
  corePlugins: { preflight: false },
  theme: {
    extend: {
      colors: {
        canvas: '#041524',
        surface: '#091f31',
        'surface-raised': '#0d2940',
        'panel-border': '#1a405a',
        ink: '#ecf4ff',
        muted: '#9ebddc',
        'action-blue': '#1b6cff',
        'accent-cyan': '#16d4ff',
        'notice-amber': '#ffc162',
      },
      borderRadius: {
        panel: '9px',
      },
    },
  },
} satisfies Config
