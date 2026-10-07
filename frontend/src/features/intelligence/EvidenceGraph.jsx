import { useMemo, useState } from 'react'
import { Panel } from '../../components/common/Panel'

const palette = ['#35618c', '#c98a3b', '#66866f', '#8f7195', '#5d9b9b']

export function EvidenceGraph({ graph }) {
  const [selectedNodeId, setSelectedNodeId] = useState(null)
  const positions = useMemo(() => positionNodes(graph.nodes), [graph.nodes])
  const selectedNode = graph.nodes.find((node) => node.id === selectedNodeId) ?? null
  const connectedEdges = graph.relationships.filter((edge) => !selectedNodeId || edge.source_node_id === selectedNodeId || edge.target_node_id === selectedNodeId)
  const connectedNodeIds = new Set(connectedEdges.flatMap((edge) => [edge.source_node_id, edge.target_node_id]))

  return <Panel className="overflow-hidden"><div className="flex flex-col justify-between gap-3 border-b border-line px-5 py-4 md:flex-row md:items-center"><div><h2 className="text-base font-semibold text-ink">Evidence graph</h2><p className="mt-1 text-sm text-muted">Select evidence to inspect deterministic spatial links.</p></div><span className="technical-label text-system">{graph.nodes.length} nodes / {graph.relationships.length} edges</span></div><div className="grid xl:grid-cols-[minmax(0,1fr)_300px]"><div className="min-h-[420px] border-b border-line bg-[#13181c] xl:border-b-0 xl:border-r"><svg viewBox="0 0 820 460" className="h-full min-h-[420px] w-full" role="img" aria-label="Interactive evidence relationship graph"><defs><pattern id="graph-grid" width="32" height="32" patternUnits="userSpaceOnUse"><path d="M 32 0 L 0 0 0 32" fill="none" stroke="#26323a" strokeWidth="1" /></pattern></defs><rect width="820" height="460" fill="url(#graph-grid)" />{graph.relationships.map((edge) => { const source = positions.get(edge.source_node_id); const target = positions.get(edge.target_node_id); const isHighlighted = !selectedNodeId || edge.source_node_id === selectedNodeId || edge.target_node_id === selectedNodeId; return source && target ? <line key={edge.id} x1={source.x} y1={source.y} x2={target.x} y2={target.y} stroke={isHighlighted ? '#6d99c2' : '#34424b'} strokeWidth={isHighlighted ? '1.8' : '1'} opacity={isHighlighted ? '0.85' : '0.35'} /> : null })}{graph.nodes.map((node, index) => { const position = positions.get(node.id); const active = !selectedNodeId || connectedNodeIds.has(node.id); const isSelected = node.id === selectedNodeId; return position ? <g key={node.id} role="button" tabIndex="0" aria-label={`Select ${node.evidence_class}`} onClick={() => setSelectedNodeId(node.id)} onKeyDown={(event) => { if (event.key === 'Enter' || event.key === ' ') setSelectedNodeId(node.id) }} className="cursor-pointer"><circle cx={position.x} cy={position.y} r={isSelected ? '18' : '14'} fill={palette[index % palette.length]} opacity={active ? '1' : '0.25'} stroke={isSelected ? '#ffffff' : '#13181c'} strokeWidth={isSelected ? '3' : '2'} /><text x={position.x} y={position.y + 31} textAnchor="middle" fill={active ? '#e5e7eb' : '#64748b'} fontSize="11">{node.evidence_class}</text></g> : null })}</svg></div><aside className="p-5"><p className="technical-label text-system">{selectedNode ? 'Selected evidence' : 'Graph selection'}</p>{selectedNode ? <div className="mt-4 space-y-4"><div><h3 className="text-lg font-semibold text-ink">{selectedNode.evidence_class}</h3><p className="mt-1 text-sm text-muted">Detector: {selectedNode.original_detector_class}</p></div><Metric label="Confidence" value={`${(selectedNode.confidence * 100).toFixed(1)}%`} /><Metric label="Coordinate status" value={selectedNode.coordinate_source === 'reconstructed_3d' ? `3D registered · ${Math.round((selectedNode.coordinate_confidence ?? 0) * 100)}% geometry support` : 'Image-plane fallback'} /><Metric label="Source image" value={selectedNode.source_image ?? 'Unavailable'} /><Metric label="Cluster" value={selectedNode.cluster_id ?? 'Independent'} /><div className="border-t border-line pt-4"><p className="technical-label text-muted">Connected evidence</p><ul className="mt-3 space-y-2">{connectedEdges.map((edge) => <li key={edge.id} className="flex justify-between gap-3 text-xs"><span className="text-ink">{edge.relationship.replaceAll('_', ' ')}</span><span className="font-mono text-muted">{edge.distance == null ? `${(edge.confidence * 100).toFixed(0)}%` : `${edge.distance.toFixed(1)} px`}</span></li>)}</ul></div></div> : <p className="mt-4 text-sm leading-6 text-muted">Choose a node to highlight connected evidence, distances, and relationship confidence.</p>}</aside></div></Panel>
}

function Metric({ label, value }) {
  return <div><p className="technical-label text-muted">{label}</p><p className="mt-1 break-all text-sm text-ink">{value}</p></div>
}

function positionNodes(nodes) {
  const positions = new Map()
  const coordinateNodes = nodes.map((node) => ({ node, coordinates: node.metadata?.image_plane_coordinates ?? node.coordinates })).filter(({ coordinates }) => coordinates?.x != null && coordinates?.y != null)
  const xValues = coordinateNodes.map(({ coordinates }) => coordinates.x)
  const yValues = coordinateNodes.map(({ coordinates }) => coordinates.y)
  const xRange = Math.max(...xValues, 1) - Math.min(...xValues, 0)
  const yRange = Math.max(...yValues, 1) - Math.min(...yValues, 0)

  nodes.forEach((node, index) => {
    const coordinates = node.metadata?.image_plane_coordinates ?? node.coordinates
    if (coordinates?.x != null && xRange > 0 && yRange > 0) {
      positions.set(node.id, { x: 70 + ((coordinates.x - Math.min(...xValues)) / xRange) * 680, y: 60 + ((coordinates.y - Math.min(...yValues)) / yRange) * 320 })
      return
    }
    const angle = (index / Math.max(nodes.length, 1)) * Math.PI * 2
    positions.set(node.id, { x: 410 + Math.cos(angle) * 150, y: 230 + Math.sin(angle) * 130 })
  })
  return positions
}
