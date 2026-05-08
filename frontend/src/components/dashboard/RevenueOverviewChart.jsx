import { useMemo, useState } from 'react'

const defaultData = [
  { name: 'Jan', value: 160000000 },
  { name: 'Feb', value: 185000000 },
  { name: 'Mar', value: 210000000 },
  { name: 'Apr', value: 198000000 },
  { name: 'May', value: 230000000 },
  { name: 'Jun', value: 256000000 },
  { name: 'Jul', value: 244000000 },
  { name: 'Aug', value: 271000000 },
  { name: 'Sep', value: 286000000 },
  { name: 'Oct', value: 258000000 },
  { name: 'Nov', value: 276000000 },
  { name: 'Dec', value: 272000000 },
]

const rupiahFormatter = new Intl.NumberFormat('id-ID', {
  style: 'currency',
  currency: 'IDR',
  maximumFractionDigits: 0,
})

function formatRupiah(value) {
  return rupiahFormatter.format(value).replace(/\s/g, ' ')
}

function formatCompactRupiah(value) {
  if (value >= 1000000000) return `Rp ${(value / 1000000000).toFixed(2)}B`
  if (value >= 1000000) return `Rp ${Math.round(value / 1000000)}M`
  return formatRupiah(value)
}

function buildLinePath(points) {
  return points
    .map((point, index) => `${index === 0 ? 'M' : 'L'} ${point.x.toFixed(2)} ${point.y.toFixed(2)}`)
    .join(' ')
}

export default function RevenueOverviewChart({
  data = defaultData,
  title = 'Revenue Overview',
  subtitle = 'Monthly performance snapshot',
  description = 'Investor-style revenue movement with monthly points, peak visibility, and clean trend reading for operational reviews.',
  onPointSelect,
}) {
  const [activeIndex, setActiveIndex] = useState(data.length - 1)

  const chart = useMemo(() => {
    const width = 760
    const height = 300
    const padding = { top: 26, right: 28, bottom: 42, left: 58 }
    const values = data.map((item) => Number(item.value || 0))
    const minValue = Math.min(...values)
    const maxValue = Math.max(...values)
    const range = Math.max(maxValue - minValue, 1)

    const points = data.map((item, index) => {
      const x = padding.left + (index / Math.max(data.length - 1, 1)) * (width - padding.left - padding.right)
      const y = padding.top + ((maxValue - Number(item.value || 0)) / range) * (height - padding.top - padding.bottom)
      return { ...item, x, y }
    })

    const linePath = buildLinePath(points)
    const areaPath = `${linePath} L ${points.at(-1)?.x || padding.left} ${height - padding.bottom} L ${padding.left} ${height - padding.bottom} Z`
    const gridValues = [0, 0.25, 0.5, 0.75, 1].map((ratio) => maxValue - range * ratio)

    return { width, height, padding, points, linePath, areaPath, gridValues, minValue, maxValue }
  }, [data])

  const total = data.reduce((sum, item) => sum + Number(item.value || 0), 0)
  const activePoint = chart.points[activeIndex] || chart.points.at(-1)
  const firstValue = Number(data[0]?.value || 0)
  const lastValue = Number(data.at(-1)?.value || 0)
  const growth = firstValue > 0 ? ((lastValue - firstValue) / firstValue) * 100 : 0
  const peak = data.reduce((best, item) => Number(item.value) > Number(best.value) ? item : best, data[0] || { value: 0, name: '-' })

  function selectPoint(index) {
    setActiveIndex(index)
    const point = data[index]
    onPointSelect?.(point)
  }

  return (
    <article className="investor-chart-card">
      <div className="investor-chart-header">
        <div>
          <p className="eyebrow">Revenue Analytics</p>
          <h2>{title}</h2>
          <p>{subtitle}</p>
        </div>
        <div className="investor-chart-value">
          <strong>{formatRupiah(total)}</strong>
          <span className={growth >= 0 ? 'market-up' : 'market-down'}>
            {growth >= 0 ? '+' : ''}{growth.toFixed(1)}% YTD
          </span>
        </div>
      </div>

      <p className="investor-chart-description">{description}</p>

      <div className="investor-chart-meta">
        <div>
          <span>Selected Month</span>
          <strong>{activePoint?.name || '-'} - {formatRupiah(activePoint?.value || 0)}</strong>
        </div>
        <div>
          <span>Peak Month</span>
          <strong>{peak.name} - {formatCompactRupiah(peak.value)}</strong>
        </div>
        <div>
          <span>Average</span>
          <strong>{formatCompactRupiah(total / Math.max(data.length, 1))}</strong>
        </div>
      </div>

      <div className="investor-chart-frame">
        <svg
          viewBox={`0 0 ${chart.width} ${chart.height}`}
          role="img"
          aria-label={`${title}, total ${formatRupiah(total)}`}
          preserveAspectRatio="none"
        >
          <defs>
            <linearGradient id="revenueLineGradient" x1="0" x2="1" y1="0" y2="0">
              <stop offset="0%" stopColor="#2563eb" />
              <stop offset="52%" stopColor="#10b981" />
              <stop offset="100%" stopColor="#f97316" />
            </linearGradient>
            <linearGradient id="revenueAreaGradient" x1="0" x2="0" y1="0" y2="1">
              <stop offset="0%" stopColor="#2563eb" stopOpacity="0.22" />
              <stop offset="100%" stopColor="#2563eb" stopOpacity="0.02" />
            </linearGradient>
          </defs>

          {chart.gridValues.map((value) => {
            const y = chart.padding.top + ((chart.maxValue - value) / Math.max(chart.maxValue - chart.minValue, 1)) * (chart.height - chart.padding.top - chart.padding.bottom)
            return (
              <g key={value}>
                <line x1={chart.padding.left} x2={chart.width - chart.padding.right} y1={y} y2={y} className="chart-grid-line" />
                <text x={chart.padding.left - 12} y={y + 4} textAnchor="end" className="chart-axis-label">
                  {formatCompactRupiah(value)}
                </text>
              </g>
            )
          })}

          <path d={chart.areaPath} fill="url(#revenueAreaGradient)" />
          <path d={chart.linePath} className="revenue-line" />

          {chart.points.map((point, index) => (
            <g key={point.name}>
              <line x1={point.x} x2={point.x} y1={chart.padding.top} y2={chart.height - chart.padding.bottom} className={index === activeIndex ? 'chart-crosshair active' : 'chart-crosshair'} />
              <circle
                cx={point.x}
                cy={point.y}
                r={index === activeIndex ? 7 : 4.5}
                className={index === activeIndex ? 'revenue-dot active' : 'revenue-dot'}
                onClick={() => selectPoint(index)}
              />
              <text x={point.x} y={chart.height - 14} textAnchor="middle" className="chart-axis-label">
                {point.name}
              </text>
            </g>
          ))}
        </svg>
      </div>
    </article>
  )
}
