"""Local fixes evidenced by actual renders; no complete asset regeneration."""
import sys,math,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
stem=sys.argv[sys.argv.index('--')+1];bpy.ops.wm.open_mainfile(filepath=str(ROOT/(stem+'.blend')))
# Rear nameplate previously faced inward and was mirrored from the chase camera.
for o in bpy.data.objects:
    if o.name.startswith('Rear chassis identification'):o.rotation_euler.z=0;o['chase_lettering_corrected']=True
# Road paint is sub-2mm, not centimetres above the asphalt.
adjust={'Continuous edge line':.0105,'Broken lane guide':.0115,'Start finish checker':.0252,'Grid transverse paint':.0202,'Grid box edge':.0202}
for o in bpy.data.objects:
    if o.type!='MESH' or o.get('paint_thickness_corrected'):continue
    for prefix,delta in adjust.items():
        if o.name.startswith(prefix):
            for v in o.data.vertices:v.co.z-=delta
            o['paint_thickness_corrected']=True;break
if stem in ['track','world']:
    meta=json.loads((ROOT/'track-centerline.json').read_text());add_full_width_bridge_deck(meta['samples'],bpy.data.collections['SUNSET_COAST_CIRCUIT_ASSET'],bpy.data.objects['SUNSET_COAST_CIRCUIT__ROOT'])
if stem=='world':
    # The dome is self-lit; direct sunlight must not wash out its purple zenith.
    m=bpy.data.materials['Sunset sky / original image'];p=m.node_tree.nodes['Principled BSDF']
    for l in list(m.node_tree.links):
        if l.to_node==p and l.to_socket==p.inputs['Base Color']:m.node_tree.links.remove(l)
    p.inputs['Base Color'].default_value=(0,0,0,1);p.inputs['Emission Strength'].default_value=.95
    # Position three foreground palms in the coastal verge, away from track/pit lane.
    col=bpy.data.collections['SUNSET_COAST_WORLD_ASSET'];rt=bpy.data.objects['SUNSET_COAST_WORLD__ROOT'];land=bpy.data.objects['Sculpted island / road-conforming embankments'];template=bpy.data.objects['Detailed coconut palm / linked master']
    idx=int(meta['start_finish_s_m']/meta['length_m']*len(meta['samples']));a=meta['samples'][idx];origin=Vector(a['position']);d=Vector((*a['tangent'][:2],0));left=Vector((-d.y,d.x,0))
    for k,along in enumerate([10,40,75]):
        name='Coastal foreground palm '+str(k)
        if bpy.data.objects.get(name):continue
        pos=origin+d*along-left*17.2;hit=land.ray_cast(Vector((pos.x,pos.y,150)),Vector((0,0,-1)))
        if not hit[0]:continue
        o=bpy.data.objects.new(name,template.data);col.objects.link(o);o.parent=rt;o.location=(pos.x,pos.y,hit[1].z-.05);sc=.98+k*.07;o.scale=(sc,sc,sc);o.rotation_euler.z=k*2.1
    # A preview-only sky bounce card reveals engine and suspension in the rear view.
    if not bpy.data.objects.get('Chase bounce card / preview sky fill'):
        car=bpy.data.objects['APEX_07__SPEED__ROOT'];forward=car.rotation_euler.to_matrix()@Vector((0,1,0));area('Chase bounce card / preview sky fill',tuple(car.location-forward*12+Vector((0,0,12))),tuple(car.location+Vector((0,0,1))),1800,(.55,.63,1),18)
cols={'buggy':'BUGGY_07_ASSET','track':'SUNSET_COAST_CIRCUIT_ASSET','world':'SUNSET_COAST_WORLD_ASSET'}
save_export(stem,bpy.data.collections[cols[stem]])
print('QUALITY_FIXES_SAVED',stem,flush=True)
