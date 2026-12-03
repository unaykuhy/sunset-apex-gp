"""Render a single saved asset view per bounded Blender process."""
import sys,math,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
args=sys.argv[sys.argv.index('--')+1:];view=args[0]
if view in ['chase','aerial','bridge']:
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/'world.blend'))
    if view=='chase':
        bpy.context.scene.camera=bpy.data.objects['SUNSET APEX GP / actual rear chase'];render('chase-sunset-coast.png',1280,800,8)
    elif view=='aerial':
        camera('Coastal circuit aerial QA',(-375,-480,400),(-10,-5,0),43);render('world-aerial.png',1120,840,6)
    else:
        data=json.loads((ROOT/'track-centerline.json').read_text());ids=[i for i,a in enumerate(data['samples']) if a['bridge']];i=ids[len(ids)//2];p=Vector(data['samples'][i]['position']);d=Vector((*data['samples'][i]['tangent'][:2],0));left=Vector((-d.y,d.x,0));camera('Bridge structural detail',tuple(p+left*43-d*35+Vector((0,0,16))),tuple(p+d*12-Vector((0,0,6))),45);render('ocean-bridge.png',1120,700,6)
elif view in ['track-top','crest']:
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/'track.blend'))
    if view=='track-top':bpy.context.scene.camera=bpy.data.objects['Circuit top view'];render('track-top.png',1280,1100,10)
    else:
        data=json.loads((ROOT/'track-centerline.json').read_text());entry=next(f for f in data['features'] if f['name']=='BLIND CREST');i=int((entry['s_m']/data['length_m']+.015)*len(data['samples']))%len(data['samples']);a=data['samples'][i];p=Vector(a['position']);d=Vector((*a['tangent'][:2],0));camera('Blind crest QA',tuple(p-d*50+Vector((0,0,18))),tuple(p+d*30),42);render('track-blind-crest.png',1280,800,10)
print('SINGLE_VIEW_RENDER_COMPLETE',view,flush=True)
