import { useCallback, useEffect, useState } from 'react'
import { ErrorState } from '../../components/common/ErrorState'
import { LoadingSpinner } from '../../components/common/LoadingSpinner'
import { Panel } from '../../components/common/Panel'
import { getEvidenceGraph } from '../../services/api/intelligence'
import { EvidenceGraph } from './EvidenceGraph'
import { isCompletedCase } from '../../constants/caseStatus'

export function IntelligencePanel({ caseId, caseStatus }) {
  const [data, setData] = useState(null)
  const [error, setError] = useState(null)

  const loadIntelligence = useCallback(async () => {
    if (!caseId || !isCompletedCase(caseStatus)) return
    setData(null)
    setError(null)

    try {
      const graph = await getEvidenceGraph(caseId)
      setData({
        graph,
        relationships: graph.relationships,
        statistics: graph.statistics,
        timeline: graph.timeline,
      })
    } catch (requestError) {
      setError(requestError.response?.data?.detail ?? 'Evidence intelligence could not be loaded from the backend.')
    }
  }, [caseId, caseStatus])

  useEffect(() => {
    loadIntelligence()
  }, [loadIntelligence])

  if (!isCompletedCase(caseStatus)) {
    return <div className="p-5 text-sm text-muted">Evidence intelligence becomes available after reconstruction is completed.</div>
  }
  if (error) return <div className="p-5"><ErrorState message={error} onRetry={loadIntelligence} /></div>
  if (!data) return <div className="p-5"><LoadingSpinner label="Building evidence intelligence" /></div>

  const nodeMap = new Map(data.graph.nodes.map((node) => [node.id, node]))
  const registeredCount = data.graph.nodes.filter((node) => node.coordinate_source === 'reconstructed_3d').length

  return <div className="space-y-5 p-5">
    <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
      <Summary label="Evidence nodes" value={data.statistics.node_count} />
      <Summary label="Relationships" value={data.statistics.relationship_count} />
      <Summary label="Clusters" value={data.statistics.cluster_summary.length} />
      <Summary label="Scene density" value={data.statistics.object_density} />
      <Summary label="3D registered" value={`${registeredCount} / ${data.graph.nodes.length}`} />
    </div>

    <EvidenceGraph graph={{ ...data.graph, relationships: data.relationships }} />

    <Panel className="p-5">
      <h2 className="text-base font-semibold text-ink">Evidence statistics</h2>
      <div className="mt-4 grid gap-5 lg:grid-cols-3">
        <StatisticsList title="Top evidence classes" values={data.statistics.top_evidence_classes} />
        <StatisticsList title="Confidence histogram" values={data.statistics.confidence_histogram} />
        <StatisticsList title="Relationship counts" values={data.statistics.relationship_counts} />
      </div>
    </Panel>

    <Panel className="p-5">
      <h2 className="text-base font-semibold text-ink">Relationship table</h2>
      <div className="mt-4 overflow-x-auto">
        <table className="min-w-[760px] w-full text-left text-sm">
          <thead className="border-b border-line text-muted">
            <tr>{['Source', 'Relationship', 'Target', 'Distance', 'Confidence', 'Scope'].map((label) => <th key={label} className="px-0 py-3 font-normal">{label}</th>)}</tr>
          </thead>
          <tbody>
            {data.relationships.map((relationship) => <tr key={relationship.id} className="border-b border-line last:border-0">
              <td className="px-0 py-3 text-ink">{nodeMap.get(relationship.source_node_id)?.evidence_class}</td>
              <td className="px-0 py-3 font-mono text-xs text-system">{relationship.relationship}</td>
              <td className="px-0 py-3 text-ink">{nodeMap.get(relationship.target_node_id)?.evidence_class}</td>
              <td className="px-0 py-3 font-mono text-xs text-muted">{relationship.distance == null ? '—' : `${relationship.distance.toFixed(1)} px`}</td>
              <td className="px-0 py-3 font-mono text-xs text-muted">{(relationship.confidence * 100).toFixed(1)}%</td>
              <td className="px-0 py-3 text-xs text-muted">{relationship.same_image ? 'Same image' : 'Cross image'}</td>
            </tr>)}
          </tbody>
        </table>
      </div>
    </Panel>

    <div className="grid gap-5 xl:grid-cols-2">
      <Panel className="p-5">
        <h2 className="text-base font-semibold text-ink">Cluster summary</h2>
        <div className="mt-4 space-y-3">
          {data.statistics.cluster_summary.map((cluster) => <div key={cluster.id} className="border-b border-line pb-3 last:border-0">
            <div className="flex justify-between gap-4"><span className="font-mono text-xs text-system">{cluster.id}</span><span className="text-sm text-ink">{cluster.node_count} evidence item(s)</span></div>
            <p className="mt-2 text-xs text-muted">{Object.entries(cluster.classes).map(([name, count]) => `${name}: ${count}`).join(' · ')}</p>
          </div>)}
        </div>
      </Panel>

      <Panel className="p-5">
        <h2 className="text-base font-semibold text-ink">Factual investigation timeline</h2>
        <ol className="mt-4 space-y-4">
          {data.timeline.map((item) => <li key={`${item.timestamp}-${item.type}`} className="border-l border-system pl-4">
            <p className="technical-label text-evidence">{new Date(item.timestamp).toLocaleString()}</p>
            <h3 className="mt-1 text-sm font-medium text-ink">{item.event}</h3>
            <p className="mt-1 text-xs text-muted">{item.detail}</p>
          </li>)}
        </ol>
      </Panel>
    </div>
  </div>
}

function Summary({ label, value }) {
  return <div className="border border-line bg-[#181d21] p-4"><p className="technical-label text-muted">{label}</p><p className="mt-3 font-mono text-xl text-ink">{value}</p></div>
}

function StatisticsList({ title, values = {} }) {
  const entries = Array.isArray(values)
    ? values.map((item) => [item.label ?? item.class ?? item.name, item.count ?? item.value])
    : Object.entries(values)

  return <div>
    <h3 className="technical-label text-muted">{title}</h3>
    <div className="mt-3 space-y-2">
      {entries.length ? entries.map(([label, value]) => <div key={label} className="flex items-center justify-between gap-3 border-b border-line pb-2 text-sm last:border-0"><span className="text-ink">{label}</span><span className="font-mono text-xs text-system">{value}</span></div>) : <p className="text-sm text-muted">No recorded values.</p>}
    </div>
  </div>
}
