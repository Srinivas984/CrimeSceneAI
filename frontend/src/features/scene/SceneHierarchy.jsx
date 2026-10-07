export function SceneHierarchy({ graph, onSelect }) {
  if (!graph) return null
  return <details className="scene-quality"><summary>Scene record hierarchy</summary>
    <p>{graph.notice}</p>
    {graph.nodes.filter(node=>node.kind==='collection'&&node.id!=='scene-root').map(group=><section key={group.id}>
      <h3>{group.label}</h3><ul>{graph.edges.filter(edge=>edge.source===group.id).map(edge=>{
        const node=graph.nodes.find(item=>item.id===edge.target)
        if(!node)return null
        const label=`${node.label} · ${node.status} · ${(node.confidence*100).toFixed(0)}% support`
        return <li key={node.id}>{node.evidence_id||node.camera_id?<button onClick={()=>onSelect(node.evidence_id??`camera:${node.camera_id}`)}>{label}</button>:label}</li>
      })}</ul>
    </section>)}
    <h3>Surface knowledge gaps</h3><ul>{graph.gaps.map(gap=><li key={gap.kind}>{gap.kind}: {gap.status} · {gap.confidence}% support — {gap.reason}</li>)}</ul>
  </details>
}
