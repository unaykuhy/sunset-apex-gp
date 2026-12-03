"""Reimport the final optimized buggy GLB and render its actual exported geometry."""
import sys,json,math,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
C=reset('GLB_ROUNDTRIP_QA');source=ROOT/'buggy.glb';bpy.ops.import_scene.gltf(filepath=str(source))
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH'];wheels=[o for o in bpy.context.scene.objects if o.name.startswith('WHEEL_') and 'radius_m' in o]
assert len(wheels)==4,('Expected four independent wheel pivots',len(wheels));points=[o.matrix_world@Vector(p) for o in meshes for p in o.bound_box];lo=[min(p[i] for p in points) for i in range(3)];hi=[max(p[i] for p in points) for i in range(3)];dims=[hi[i]-lo[i] for i in range(3)];assert 2.6<dims[0]<3.4 and 3.8<dims[1]<4.5 and 1.9<dims[2]<2.4,dims
tris=0
for o in meshes:o.data.calc_loop_triangles();tris+=len(o.data.loop_triangles)
assert tris==204732,('Triangle roundtrip mismatch',tris)
# Test pivot rotation and restoration only; no gameplay behavior is inferred.
for w in wheels:
    old=w.rotation_euler.copy();w.rotation_euler.x+=.25;bpy.context.view_layer.update();assert all(math.isfinite(v) for row in w.matrix_world for v in row);w.rotation_euler=old
bpy.context.view_layer.update()
result={'file':'buggy.glb','sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'Blender_glb_reimport':'PASS','mesh_objects':len(meshes),'triangles':tris,'wheel_pivots':len(wheels),'wheel_pivot_rotation_restore':'PASS','bounding_box_min_blender_m':lo,'bounding_box_max_blender_m':hi,'dimensions_m':dims,'render':'previews/buggy-glb-roundtrip.png'}
(ROOT/'glb-roundtrip.json').write_text(json.dumps(result,indent=2));print('GLB_ROUNDTRIP_PASS',json.dumps(result),flush=True)
stage=collection('QA_STUDIO__NOT_AN_ASSET');ground=mat('QA neutral stage',(.06,.045,.055),.05,.42);box('QA stage',(0,0,-.08),(100,100,.12),ground,stage,radius=0)
area('QA warm key',(4,2,7),(0,0,1),1350,(1,.71,.43),5);area('QA violet fill',(-4,-1,4),(0,0,1),1000,(.48,.55,1),4);area('QA rear key',(1,-5,4),(0,-.3,1),1400,(1,.36,.14),3)
camera('Final exported GLB / rear three-quarter',(4.9,-7.2,3.35),(0,-.1,1.03),48);render('buggy-glb-roundtrip.png',1120,700,12)
print('GLB_ROUNDTRIP_RENDER_COMPLETE',flush=True)
