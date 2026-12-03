"""Local structural correction: full-width bridge slab, no rebuild of completed assets."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
stem=sys.argv[sys.argv.index('--')+1];bpy.ops.wm.open_mainfile(filepath=str(ROOT/(stem+'.blend')))
data=json.loads((ROOT/'track-centerline.json').read_text());col=bpy.data.collections['SUNSET_COAST_CIRCUIT_ASSET'];rt=bpy.data.objects['SUNSET_COAST_CIRCUIT__ROOT']
add_full_width_bridge_deck(data['samples'],col,rt)
if stem=='track':save_export('track',col)
else:bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'world.blend'),compress=True)
print('BRIDGE_FOUNDATION_SAVED',stem,flush=True)
