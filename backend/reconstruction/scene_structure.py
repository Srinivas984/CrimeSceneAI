"""Read-only scene hierarchy, separate from the persisted Evidence Graph engine.

Collection membership describes records, not physical room membership. Missing
surface segmentation is represented as a gap, never a fabricated wall or doorway.
"""
import math


def valid_position(item):
    position=item.get('position')
    return (item.get('coordinate_source') in ('reconstructed_3d','dense_ray_estimate','synthetic_ground_truth')
            and isinstance(position,(list,tuple)) and len(position)==3
            and all(isinstance(v,(int,float)) and math.isfinite(v) for v in position))


def support(item):
    value=item.get('coordinate_confidence')
    return float(value) if isinstance(value,(int,float)) and math.isfinite(value) and 0<=value<=1 else 0.0


def add_scene_structure(scene):
    nodes=[{'id':'scene-root','label':'Scene records','kind':'collection','status':'CONFIRMED','confidence':1.0}]
    edges=[]
    groups=(('environment','Environment'),('evidence','Evidence observations'),('cameras','Camera observations'))
    for identifier,label in groups:
        nodes.append({'id':identifier,'label':label,'kind':'collection','status':'CONFIRMED','confidence':1.0})
        edges.append({'source':'scene-root','target':identifier,'type':'CONTAINS_RECORDS','status':'CONFIRMED','confidence':1.0})
    for item in sorted(scene.get('evidence',[]),key=lambda item:item['id']):
        identifier='observation:'+item['id']
        nodes.append({'id':identifier,'label':f"{item['label']} — {item['class']}",'kind':'evidence',
                      'evidence_id':item['id'],'status':item.get('status','UNKNOWN'),
                      'confidence':support(item) if valid_position(item) else 0.0})
        edges.append({'source':'evidence','target':identifier,'type':'CONTAINS_RECORDS','status':'CONFIRMED','confidence':1.0})
    for camera in sorted(scene.get('cameras',[]),key=lambda item:str(item['id'])):
        identifier='camera:'+str(camera['id'])
        nodes.append({'id':identifier,'label':camera.get('name',identifier),'kind':'camera',
                      'camera_id':str(camera['id']),'status':camera.get('status','ESTIMATED'),
                      'confidence':support(camera)})
        edges.append({'source':'cameras','target':identifier,'type':'CONTAINS_RECORDS','status':'CONFIRMED','confidence':1.0})
    geometry=scene.get('geometry',{})
    if any(geometry.get(key) for key in ('mesh_url','point_cloud_url','glb_url')):
        nodes.append({'id':'geometry','label':'Existing geometry asset (unsegmented)','kind':'geometry',
                      'status':'ESTIMATED' if scene.get('provenance')!='synthetic_ground_truth' else 'CONFIRMED',
                      'confidence':0.0 if scene.get('provenance')!='synthetic_ground_truth' else 1.0})
        edges.append({'source':'environment','target':'geometry','type':'CONTAINS_RECORDS','status':'CONFIRMED','confidence':1.0})
    return {**scene,'scene_graph':{'nodes':nodes,'edges':edges,
        'gaps':[{'kind':kind,'status':'UNKNOWN','confidence':0.0,'reason':'No independently segmented surface is supplied'}
                for kind in ('room','wall','floor','door','window')],
        'notice':'Record hierarchy only. It does not establish physical containment, object identity, or on/beside/around relationships. Zero support denotes unavailable confidence, not a calibrated probability.'}}
