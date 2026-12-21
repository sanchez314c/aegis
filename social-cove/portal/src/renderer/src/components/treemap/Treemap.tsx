import React, { useRef, useEffect, useCallback } from 'react'
import * as d3 from 'd3'

export interface TreemapChild {
  name: string
  value: number
  recency: number
  collectionId: string
}

export interface TreemapData {
  name: string
  children: TreemapChild[]
}

export interface TreemapProps {
  data: TreemapData | null
  onSelect: (collectionId: string) => void
  selectedId: string | null
}

const PADDING = 3
const COLOR_COOL = '#4a5568'
const COLOR_WARM = '#14b8a6'

export default function Treemap({ data, onSelect, selectedId }: TreemapProps): React.JSX.Element {
  const containerRef = useRef<HTMLDivElement>(null)
  const svgRef = useRef<SVGSVGElement>(null)
  const sizeRef = useRef<{ w: number; h: number }>({ w: 0, h: 0 })

  const colorScale = useCallback(
    (recency: number) => d3.interpolateRgb(COLOR_COOL, COLOR_WARM)(Math.max(0, Math.min(1, recency))),
    [],
  )

  const renderTreemap = useCallback(
    (width: number, height: number) => {
      const svg = d3.select(svgRef.current)
      svg.attr('width', width).attr('height', height)
      svg.selectAll('*').remove()

      if (!data || !data.children || data.children.length === 0) {
        svg.append('text')
          .attr('x', width / 2).attr('y', height / 2)
          .attr('text-anchor', 'middle').attr('dominant-baseline', 'central')
          .attr('fill', '#8a8a9a').attr('font-size', '14px')
          .text('No collections yet')
        return
      }

      const root = d3.hierarchy<TreemapData | TreemapChild>(data)
        .sum((d) => ('value' in d ? (d as TreemapChild).value : 0))
        .sort((a, b) => (b.value ?? 0) - (a.value ?? 0))

      d3.treemap<TreemapData | TreemapChild>()
        .tile(d3.treemapSquarify)
        .size([width, height])
        .padding(PADDING)(root)

      const leaves = root.leaves() as d3.HierarchyRectangularNode<TreemapChild>[]

      for (const leaf of leaves) {
        const cellW = leaf.x1 - leaf.x0
        const cellH = leaf.y1 - leaf.y0
        const isSelected = leaf.data.collectionId === selectedId

        const g = svg.append('g')
          .attr('transform', `translate(${leaf.x0},${leaf.y0})`)
          .style('cursor', 'pointer')

        g.append('rect')
          .attr('width', cellW).attr('height', cellH)
          .attr('rx', 4).attr('ry', 4)
          .attr('fill', colorScale(leaf.data.recency))
          .on('click', () => onSelect(leaf.data.collectionId))

        if (isSelected) {
          g.append('rect')
            .attr('width', cellW).attr('height', cellH)
            .attr('rx', 4).attr('ry', 4)
            .attr('fill', 'none')
            .attr('stroke', 'rgba(20,184,166,0.7)')
            .attr('stroke-width', 2)
            .attr('pointer-events', 'none')
        }

        if (cellW > 60 && cellH > 24) {
          const maxChars = Math.floor(cellW / 7)
          const label = leaf.data.name
          const text = label.length > maxChars ? label.slice(0, maxChars - 1) + '…' : label

          g.append('text')
            .attr('x', cellW / 2).attr('y', cellH / 2)
            .attr('text-anchor', 'middle').attr('dominant-baseline', 'central')
            .attr('fill', '#e8e8ec').attr('font-size', '11px').attr('font-weight', '500')
            .attr('pointer-events', 'none')
            .text(text)
        }
      }
    },
    [data, selectedId, onSelect, colorScale],
  )

  useEffect(() => {
    const container = containerRef.current
    if (!container) return

    const observer = new ResizeObserver((entries) => {
      for (const entry of entries) {
        const { width, height } = entry.contentRect
        if (width > 0 && height > 0) {
          sizeRef.current = { w: width, h: height }
          renderTreemap(width, height)
        }
      }
    })

    observer.observe(container)
    return () => observer.disconnect()
  }, [renderTreemap])

  useEffect(() => {
    const { w, h } = sizeRef.current
    if (w > 0 && h > 0) renderTreemap(w, h)
  }, [data, selectedId, renderTreemap])

  return (
    <div
      ref={containerRef}
      style={{
        width: '100%',
        height: '100%',
        minHeight: 200,
        background: 'var(--bg-surface)',
        borderRadius: 'var(--radius-card)',
        overflow: 'hidden',
      }}
    >
      <svg ref={svgRef} style={{ display: 'block' }} />
    </div>
  )
}
