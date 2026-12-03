"""Targeted evidence-driven revisions after first real renders, no full rebuild."""
import sys,math,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['track']
stem=args[0];bpy.ops.wm.open_mainfile(filepath=str(ROOT/(stem+'.blend')))
# Avoid the repetitive square repair pattern observed in the first road render.
newmat=image_materials();roads=[]
for o in bpy.data.objects:
    if o.type=='MESH' and any(m and m.name.startswith('ASPHALT |') for m in o.data.materials):
        for i,m in enumerate(o.data.materials):
            if m and m.name.startswith('ASPHALT |'):o.data.materials[i]=newmat
        if o.get('asphalt_uv_tile_m',7)!=14:
            for uv in o.data.uv_layers:
                for l in uv.data:l.uv*=.5
        o['asphalt_uv_tile_m']=14;roads.append(o.name)
# Saltwater piers support bridge lamps; other lamp footings contact actual terrain.
if stem=='world':
    meta=json.loads((ROOT/'track-centerline.json').read_text());sam=meta['samples'];N=len(sam);L=meta['length_m'];land=bpy.data.objects['Sculpted island / road-conforming embankments'];dg=bpy.context.evaluated_depsgraph_get()
    poles=[o for o in bpy.data.objects if o.name=='Curved LED track pole master' or o.name.startswith('Coastal track LED pole')]
    corrected=0
    for o in poles:
        p=o.location;idx=min(range(N),key=lambda i:(sam[i]['position'][0]-p.x)**2+(sam[i]['position'][1]-p.y)**2);a=sam[idx];t=a['tangent'];left=Vector((-t[1],t[0],0));c=Vector(a['position']);side=1 if (p-c).dot(left)>0 else -1
        if a['bridge']:
            o.location=c+left*side*7.55;o.location.z=c.z+side*7.55*math.tan(a['bank_rad'])
        else:
            result=land.ray_cast(Vector((p.x,p.y,150)),Vector((0,0,-1)))
            if result[0]:o.location.z=result[1].z-.02
        o['road_sample']=idx;corrected+=1
    print('POLE_FOUNDATIONS_CORRECTED',corrected,flush=True)
# Remove orphaned superseded asphalt images/materials so the .blend stays local and compact.
for m in list(bpy.data.materials):
    if m.users==0 and m.name.startswith('ASPHALT |'):bpy.data.materials.remove(m)
for im in list(bpy.data.images):
    if im.users==0 and ('asphalt' in im.name.lower() or 'aggregate tangent' in im.name.lower()):bpy.data.images.remove(im)
colname='SUNSET_COAST_CIRCUIT_ASSET' if stem=='track' else 'SUNSET_COAST_WORLD_ASSET'
save_export(stem,bpy.data.collections[colname])
print('POLISH_SAVED',stem,'road_objects',roads,flush=True)
if '--render' in args:
    if stem=='track':
        bpy.context.scene.camera=bpy.data.objects['Circuit top view'];render('track-top.png',1280,1100,12)
        meta=json.loads((ROOT/'track-centerline.json').read_text());entry=next(f for f in meta['features'] if f['name']=='BLIND CREST');i=int((entry['s_m']/meta['length_m']+.015)*len(meta['samples']))%len(meta['samples']);a=meta['samples'][i];p=Vector(a['position']);d=Vector((*a['tangent'][:2],0));camera('Actual blind crest revision',tuple(p-d*50+Vector((0,0,18))),tuple(p+d*30),42);render('track-blind-crest.png',1280,800,12)
    elif stem=='world':
        bpy.context.scene.camera=bpy.data.objects['SUNSET APEX GP / actual rear chase'];render('chase-sunset-coast.png',1280,800,12)
        camera('Coastal circuit aerial revision',(-375,-480,400),(-10,-5,0),43);render('world-aerial.png',1280,940,12)
