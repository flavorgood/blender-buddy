"""Native Expert interaction regressions; no real provider or network."""
import os
import sys
import json
import pathlib
import time
from unittest.mock import patch
import bpy
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import blender_buddy as bb

bb.register()
ctx = bpy.context
wm = ctx.window_manager

# Native actual local subprocess milestone callbacks. No real provider.
seen=[]
python = pathlib.Path(sys.executable)
if not python.stem.lower().startswith('python'):
    name = 'python.exe' if os.name == 'nt' else f'python{sys.version_info.major}.{sys.version_info.minor}'
    python = pathlib.Path(sys.prefix) / 'bin' / name
assert python.is_file()
assert bb._run_cli([str(python),'-c','print("fixture")'], on_start=lambda:seen.append('start'),on_output=lambda:seen.append('output')).strip()=='fixture'
assert seen==['start','output'], seen

# Exact final-message file is authoritative; plausible stdout plan is not.
with patch.object(bb,'_find_codex',return_value='/fixture/codex'), patch.object(bb,'_codex_login_status',return_value='in'), patch.object(bb,'_run_cli',return_value='SUMMARY: Fake\nSTEP: button:add_cube'):
    try:
        bb._ask_via_codex('system','user')
    except bb._ExpertFault as fault:
        assert fault.kind=='empty_reply'
    else:
        raise AssertionError('stdout wrongly became a plan')

# Source-only query and mixed plan cannot create geometry/read unapproved URL.
assert bb._needs_earth_relief_source('Make the selected mesh topographically accurate to Earth')
assert not bb._needs_earth_relief_source('Make an Earth topography mesh')
assert not bb._valid_find_query('https://example.invalid/')
assert bb._valid_find_query('Earth elevation data')
summary, steps, dropped = bb._parse_plan('SUMMARY: Mixed\nSTEP: find:Earth elevation data\nSTEP: button:add_cube')
assert steps == [{'kind':'find','id':'Earth elevation data'}] and dropped == 1, (steps,dropped)

# Actual selected object edited non-destructively, previous data and transform intact.
obj=ctx.object
assert obj and obj.type=='MESH'
old_data=obj.data; old_vertices=len(obj.data.vertices)
old_matrix=obj.matrix_world.copy()
assert bb._custom_reshape_as_sphere(ctx)=={'FINISHED'}
assert obj.data is old_data and len(obj.data.vertices)==old_vertices
assert obj.matrix_world==old_matrix and obj.modifiers[-1].type=='NODES'
assert len(obj.evaluated_get(ctx.evaluated_depsgraph_get()).data.vertices)>old_vertices

# Stop waiting retires actual request state and never accepts a detached result.
bb._EXPERT_JOB.update(id=17,busy=True,kind='ask',wm=wm,timing={'worker_started':time.monotonic()})
bb._expert_job_stop_waiting()
assert not bb._EXPERT_JOB['busy'] and bb._EXPERT_JOB['id']==18 and 'Stopped waiting' in wm.buddy_answer
assert 'stopped_waiting' in bb._EXPERT_JOB['timing']
print('EXPERT_WORKFLOW_REGRESSIONS_PASS local progress, stdout rejected, source-only parse, actual sphere, stopped request')
