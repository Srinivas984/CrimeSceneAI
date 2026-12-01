"""Trusted local developer validation; no credentials are written to artifacts.

Select an existing authorized account using --username. Its short-lived signed
session is used only against this local app by the browser integration harness.
"""
import argparse
import os
import subprocess
from datetime import timedelta
from sqlmodel import Session, select
from backend.database.engine import engine
from backend.models.user import User
from backend.services.auth_service import create_token

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--username',required=True)
parser.add_argument('--calibrated',action='store_true',help='Verify the isolated photograph-derived reconstruction')
parser.add_argument('--spatial',action='store_true',help='Verify spatial inspection controls without video export')
parser.add_argument('--collision',action='store_true',help='Probe an existing recovered mesh in an isolated browser manifest')
parser.add_argument('--surface',action='store_true',help='Inspect the separate interpolated surface preview')
parser.add_argument('--case-id',help='Validate a completed persisted case')
parser.add_argument('--showcase-reference', action='store_true', help='Verify authored showcase walkthrough without importing data')
parser.add_argument('--detection-recovery', action='store_true', help='Verify recovery storyboard and model boxes')
parser.add_argument('--coverage', action='store_true', help='Verify wider-camera photo-textured reconstruction')
args=parser.parse_args()
with Session(engine) as session:
    user=session.exec(select(User).where(User.username==args.username,User.is_active.is_(True))).first()
    if user is None:
        raise SystemExit('An existing active local account is required')
    env=dict(os.environ)
    env['SCENE_VALIDATION_TOKEN']=create_token(user,'access',timedelta(minutes=10))
    if args.surface:
        env['SCENE_VALIDATION_SURFACE']='1'
    if args.case_id:
        env['SCENE_VALIDATION_CASE']=args.case_id
result=subprocess.run(['node','demo/validate_coverage.mjs' if args.coverage else 'demo/validate_detection_recovery.mjs' if args.detection_recovery else 'demo/validate_showcase_reference.mjs' if args.showcase_reference else 'demo/validate_completed_case.mjs' if args.case_id else 'demo/validate_collision_browser.mjs' if args.collision else 'demo/validate_spatial_browser.mjs' if args.spatial else 'demo/validate_calibrated_browser.mjs' if args.calibrated else 'demo/validate_browser.mjs'],env=env)
raise SystemExit(result.returncode)
