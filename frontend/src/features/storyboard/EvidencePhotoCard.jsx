import { useState } from 'react'
import { StatusBadge } from '../../components/common/StatusBadge'
import { ProtectedSourceImage } from './ProtectedSourceImage'
import { formatConfidence, isValidBoundingBox, registrationLabel } from './storyboardUtils'

export function EvidencePhotoCard({ card, caseId, onViewIn3D, selected = false }) {
  const [dimensions, setDimensions] = useState(null)
  const { bbox, detection, image, node } = card
  const hasBoundingBox = isValidBoundingBox(bbox)
  const sourceName = image?.file_name ?? node?.source_image ?? 'Source photograph unavailable'
  const registration = registrationLabel(node)
  const isRegistered = node?.coordinate_source === 'reconstructed_3d'

  return <article className={`overflow-hidden border bg-[#181d21] ${selected ? 'border-system' : 'border-line'}`}>
    <div className="flex justify-center bg-[#101417]">
      {image ? <div className="relative inline-block max-w-full" data-testid="detection-image-frame">
        <ProtectedSourceImage alt={`Source photograph ${sourceName}`} caseId={caseId} className="block h-auto max-h-[520px] max-w-full w-auto" imageId={image.id} onLoad={(event) => setDimensions({ width: event.currentTarget.naturalWidth, height: event.currentTarget.naturalHeight })} />
        {hasBoundingBox && dimensions && <svg aria-label={`Bounding box for ${node?.evidence_class ?? detection.object_name}`} className="pointer-events-none absolute inset-0 h-full w-full" preserveAspectRatio="none" viewBox={`0 0 ${dimensions.width} ${dimensions.height}`}>
          <rect data-testid="detection-bounding-box" fill="rgba(201, 138, 59, 0.08)" height={bbox[3] - bbox[1]} stroke="#c98a3b" strokeWidth={Math.max(dimensions.width / 320, 2)} width={bbox[2] - bbox[0]} x={bbox[0]} y={bbox[1]} />
          <text fill="#f2d5a7" fontSize={Math.max(dimensions.width / 34, 16)} x={bbox[0]} y={Math.max(bbox[1] - 12, 24)}>{node?.evidence_class ?? detection.object_name}</text>
        </svg>}
      </div> : <div className="flex min-h-56 items-center justify-center p-5 text-sm text-muted">No source photograph is available for this detection.</div>}
    </div>
    <div className="p-5">
      <div className="flex flex-wrap items-start justify-between gap-3"><div><p className="technical-label text-system">Detected evidence</p><h3 className="mt-2 text-xl font-semibold text-ink">{node?.evidence_class ?? detection.object_name}</h3></div><StatusBadge tone={isRegistered ? 'success' : 'evidence'}>{registration}</StatusBadge></div>
      <dl className="mt-5 grid gap-3 border-y border-line py-4 sm:grid-cols-3"><div><dt className="technical-label text-muted">Confidence</dt><dd className="mt-1 font-mono text-sm text-ink">{formatConfidence(node?.confidence ?? detection.confidence)}</dd></div><div><dt className="technical-label text-muted">Source photo</dt><dd className="mt-1 truncate text-sm text-ink" title={sourceName}>{sourceName}</dd></div><div><dt className="technical-label text-muted">Detection ID</dt><dd className="mt-1 truncate font-mono text-xs text-muted" title={detection.id}>{detection.id}</dd></div></dl>
      {hasBoundingBox ? <p className="mt-3 font-mono text-xs text-muted">Bounding box [x1, y1, x2, y2]: [{bbox.join(', ')}]</p> : <p className="mt-3 text-xs text-evidence">No persisted bounding box is available for this detection.</p>}
      <div className="mt-5 flex flex-wrap items-center justify-between gap-3"><p className="text-xs text-muted">{isRegistered ? `Coordinate provenance: reconstructed 3D (${formatConfidence(node.coordinate_confidence)} geometry support)` : 'Coordinate provenance: image-plane fallback'}</p><button className="border border-system px-3 py-2 text-xs font-semibold text-ink transition-colors hover:bg-system" disabled={!node} onClick={() => onViewIn3D?.(node)} type="button">View in 3D</button></div>
    </div>
  </article>
}
