"""Deterministic metric retrieval from scene observations; no narrative inference."""
import math
import re
from backend.reconstruction.scene_structure import valid_position, support


def metric_question(scene, question):
    q=question.casefold()
    if not any(word in q for word in ('distance','height','within','metre','meter','how far')):
        return None
    unknown=lambda text: {'answer':text,'evidence_ids':[],'status':'UNKNOWN','confidence':0.0}
    scale=scene.get('metric_scale')
    if not isinstance(scale,(int,float)) or not math.isfinite(scale) or scale<=0:
        return unknown('Metric distance and physical height require a documented scale and gravity calibration. Select two registered points in Measure for reconstruction-unit spacing.')
    observations=scene.get('evidence',[])
    labelled=[item for item in observations if re.search(r'(?<!\w)'+re.escape(item['label'].casefold())+r'(?!\w)',q)]
    matched=labelled or [item for item in observations if re.search(r'(?<!\w)'+re.escape(item['class'].casefold())+r'(?!\w)',q)]
    notice='Estimated coordinate spacing only; not physical-object identity, causation or calibrated uncertainty.'
    if scene.get('provenance')=='synthetic_ground_truth':
        notice='Authored synthetic coordinates only, not detected real-world evidence. '+notice
    if 'within' in q:
        radius_match=re.search(r'within\s+(\d+(?:\.\d+)?)\s*(?:m\b|metres?\b|meters?\b)',q)
        if not radius_match: return unknown('Specify a radius in metres and one unambiguous evidence label, for example: within 2 m of E-001.')
        if not matched and 'victim' in q:
            matched=[item for item in observations if item['class'].casefold() in ('victim','human-body','human body')]
        if len(matched)!=1: return unknown('A single recorded reference observation is required. Specify its evidence label; no victim or other reference position will be invented.')
        anchor=matched[0]
        if not valid_position(anchor): return unknown('The reference observation has no supported 3D coordinate.')
        radius=float(radius_match.group(1))
        if not math.isfinite(radius) or radius>1000: return unknown('Radius must be finite and at most 1000 metres.')
        rows=[]
        for item in sorted(observations,key=lambda item:item['id']):
            if item['id']==anchor['id'] or not valid_position(item): continue
            distance=math.dist(anchor['position'],item['position'])*scale
            if distance<=radius:
                rows.append({'evidence_id':item['id'],'label':item['label'],'distance_metres':distance,
                             'status':'ESTIMATED','confidence':min(support(anchor),support(item))})
        text='; '.join(f"{row['label']}: {row['distance_metres']:.3f} m from {anchor['label']} (ESTIMATED, {row['confidence']:.0%} geometry support)" for row in rows)
        return {'answer':(text or 'No other supported observation centres are inside that radius.')+' '+notice,
                'evidence_ids':[anchor['id']]+[row['evidence_id'] for row in rows],'measurements':rows,
                'status':'ESTIMATED','confidence':min([support(anchor)]+[row['confidence'] for row in rows])}
    if len(matched)!=2: return unknown('Specify exactly two evidence labels, for example: distance E-001 E-002. Repeated class observations do not establish distinct physical objects.')
    if not all(valid_position(item) for item in matched): return unknown('Both observations need supported 3D coordinates; image-plane fallback is not a metric location.')
    a,b=matched
    if 'height' in q:
        if scene.get('up_axis')!='Y': return unknown('Height requires an aligned vertical axis; none is recorded.')
        distance=abs(a['position'][1]-b['position'][1])*scale
        kind='vertical separation'
    else:
        distance=math.dist(a['position'],b['position'])*scale
        kind='coordinate distance'
    confidence=min(support(a),support(b))
    triage=' Includes low-confidence detection observations.' if any(item.get('low_confidence') for item in matched) else ''
    return {'answer':f"{a['label']} to {b['label']}: {distance:.3f} m {kind} (ESTIMATED, {confidence:.0%} geometry support). {notice}{triage}",
            'evidence_ids':[a['id'],b['id']],'distance_metres':distance,'measurement_kind':kind,
            'status':'ESTIMATED','confidence':confidence}
