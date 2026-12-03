"""Lossless static batching and optional vehicle LOD. Does not overwrite editable .blend."""
import sys, math, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *

def counts(col):
    vs=ts=0;meshes=0
    for o in col.all_objects:
        if o.type!='MESH':continue
        o.data.calc_loop_triangles();vs+=len(o.data.vertices);ts+=len(o.data.loop_triangles);meshes+=1
    return {'vertices':vs,'triangles':ts,'mesh_objects':meshes}

def select(objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:o.hide_set(False);o.select_set(True)
    if objs:bpy.context.view_layer.objects.active=objs[0]

def export(stem,col):
    select([o for o in col.all_objects if o.type in {'MESH','EMPTY'}])
    bpy.ops.export_scene.gltf(filepath=str(ROOT/(stem+'.glb')),export_format='GLB',use_selection=True,export_extras=True,export_yup=True,export_apply=True,export_shared_accessors=True,export_cameras=False,export_lights=False)

def optimize(stem,colname):
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/(stem+'.blend')))
    col=bpy.data.collections[colname]
    modified=[o for o in col.all_objects if o.type=='MESH' and len(o.modifiers)>0]
    if modified:
        select(modified);bpy.ops.object.convert(target='MESH')
    before=counts(col);groups={}
    for o in list(col.all_objects):
        if o.type!='MESH':continue
        if stem=='buggy':key=o.parent.name if o.parent and o.parent.name.startswith('WHEEL_') else 'BODY'
        else:
            o.data.calc_loop_triangles()
            if len(o.data.loop_triangles)>6500 or o.name.startswith(('Sky sphere','Visible setting sun','Ocean actual','Sculpted island','ROAD_SURFACE','Folded galvanised','Road deck','Raised alternating','Continuous edge','Broken lane')):key='KEEP__'+o.name
            else:
                c=o.matrix_world.translation;key='SECTOR_%d_%d'%(math.floor(c.x/80),math.floor(c.y/80))
        groups.setdefault(key,[]).append(o)
    for key,objects in groups.items():
        select(objects)
        if len(objects)>1:bpy.ops.object.join()
        o=bpy.context.view_layer.objects.active
        if o:o.name=stem.upper()+'__'+key
    after=counts(col)
    if before['triangles']!=after['triangles']:raise RuntimeError('Lossless batching changed triangle count: '+str((before,after)))
    result={'operation':'Lossless evaluated-mesh batching. Editable original blend retained.','before':before,'after':after,'geometry_triangle_count_unchanged':True}
    export(stem,col)
    if stem=='buggy':
        r=bpy.data.objects.get('APEX_07__SPEED__ROOT');paint=bpy.data.materials['07 | sunset orange metallic'];p=paint.node_tree.nodes['Principled BSDF']
        variants=[('buggy-balanced','Balanced',(.06,.48,.59),196,1.,1.04,.95),('buggy-drift','Drift',(.34,.065,.66),202,1.02,.86,1.28)]
        for fn,name,color,top,acc,grip,drift in variants:
            paint.diffuse_color=(*color,1);p.inputs['Base Color'].default_value=(*color,1);r['variant']=name;r['top_speed_kmh']=top;r['acceleration_multiplier']=acc;r['grip_multiplier']=grip;r['drift_multiplier']=drift;export(fn,col)
        # Preserve wheel pivots when simplifying. Distant AI LOD has geometric tread.
        for o in list(col.all_objects):
            if o.type!='MESH':continue
            md=o.modifiers.new('Distant AI LOD1','DECIMATE');md.ratio=.38 if 'BODY' in o.name else .43
            bpy.context.view_layer.objects.active=o;bpy.ops.object.modifier_apply(modifier=md.name)
        result['lod1']=counts(col);r['lod']='LOD1 / distant AI / visual QA required at runtime'
        for fn,name,color,top,acc,grip,drift in [('buggy-lod1','Speed',(.94,.205,.025),208,1.1,.94,1.),('buggy-balanced-lod1','Balanced',(.06,.48,.59),196,1.,1.04,.95),('buggy-drift-lod1','Drift',(.34,.065,.66),202,1.02,.86,1.28)]:
            paint.diffuse_color=(*color,1);p.inputs['Base Color'].default_value=(*color,1);r['variant']=name;r['top_speed_kmh']=top;r['acceleration_multiplier']=acc;r['grip_multiplier']=grip;r['drift_multiplier']=drift;export(fn,col)
    (ROOT/(stem+'-export-optimization.json')).write_text(json.dumps(result,indent=2))
    print('OPTIMIZATION_COMPLETE',stem,json.dumps(result),flush=True)

args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['buggy','track','world']
lookup={'buggy':'BUGGY_07_ASSET','track':'SUNSET_COAST_CIRCUIT_ASSET','world':'SUNSET_COAST_WORLD_ASSET'}
for name in args:optimize(name,lookup[name])
