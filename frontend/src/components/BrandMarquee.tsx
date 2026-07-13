import type { CSSProperties } from 'react'

// Real publications present in the indexed corpus (see /api/stats sources).
interface Brand {
  name: string
  style: CSSProperties
}

const SOURCES: Brand[] = [
  {
    name: 'The Wall Street Journal',
    style: { fontFamily: 'Georgia, serif', fontWeight: 700, letterSpacing: '-0.02em', fontSize: '15px' },
  },
  {
    name: 'CNBC',
    style: { fontFamily: 'Arial, sans-serif', fontWeight: 900, letterSpacing: '0.08em', fontSize: '13px', textTransform: 'uppercase' },
  },
  {
    name: "Barron's",
    style: { fontFamily: "'Trebuchet MS', sans-serif", fontWeight: 600, letterSpacing: '0.01em', fontSize: '15px', fontStyle: 'italic' },
  },
  {
    name: 'Forbes',
    style: { fontFamily: "'Courier New', monospace", fontWeight: 700, letterSpacing: '0.12em', fontSize: '13px', textTransform: 'uppercase' },
  },
  {
    name: 'Fox Business',
    style: { fontFamily: "Palatino, 'Book Antiqua', serif", fontWeight: 400, letterSpacing: '-0.01em', fontSize: '16px' },
  },
  {
    name: 'TechCrunch',
    style: { fontFamily: "Impact, 'Arial Narrow', sans-serif", fontWeight: 400, letterSpacing: '0.04em', fontSize: '14px' },
  },
  {
    name: 'The Verge',
    style: { fontFamily: 'Verdana, sans-serif', fontWeight: 700, letterSpacing: '-0.03em', fontSize: '13px' },
  },
]

export default function BrandMarquee() {
  return (
    <div className="mt-24 w-full max-w-md overflow-hidden">
      <style>{`
        @keyframes marquee {
          0% { transform: translateX(0); }
          100% { transform: translateX(-50%); }
        }
        .marquee-track {
          display: flex;
          width: max-content;
          animation: marquee 22s linear infinite;
        }
      `}</style>
      <div className="marquee-track">
        {[0, 1].map((copy) => (
          <div key={copy} className="flex items-center" aria-hidden={copy === 1}>
            {SOURCES.map((brand) => (
              <span
                key={`${copy}-${brand.name}`}
                className="mx-7 shrink-0 text-black/60 whitespace-nowrap"
                style={brand.style}
              >
                {brand.name}
              </span>
            ))}
          </div>
        ))}
      </div>
    </div>
  )
}
