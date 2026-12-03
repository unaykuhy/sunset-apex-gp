"""Optional GPU-instanced world; standard world.glb remains a compatibility fallback."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['world'];stem=args[0]
bpy.ops.wm.open_mainfile(filepath=str(ROOT/(stem+'.blend')));col=bpy.data.collections['SUNSET_COAST_WORLD_ASSET' if stem=='world' else 'SUNSET_COAST_CIRCUIT_ASSET'];bpy.ops.object.select_all(action='DESELECT')
for o in col.all_objects:
    if o.type in {'MESH','EMPTY'}:o.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(ROOT/(stem+'-instanced.glb')),export_format='GLB',use_selection=True,export_extras=True,export_yup=True,export_apply=True,export_shared_accessors=True,export_gpu_instances=True,export_cameras=False,export_lights=False)
print('GPU_INSTANCED_ASSET_EXPORTED',stem,flush=True)
