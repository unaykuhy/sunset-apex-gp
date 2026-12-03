"""Last visual correction from actual chase PNG: purple sky and fuller palm fronds."""
import sys,math,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'world.blend'));C=bpy.data.collections['SUNSET_COAST_WORLD_ASSET'];root=bpy.data.objects['SUNSET_COAST_WORLD__ROOT']
# Sunset's violet transition must occur within a low chase camera's visible elevation.
w,h=1536,768;u=np.linspace(-math.pi,math.pi,w);v=np.linspace(-math.pi/2,math.pi/2,h);az,el=np.meshgrid(u,v);warm=np.exp(-((np.angle(np.exp(1j*(az-.12))))/1.20)**2);up=np.clip(el/(math.pi/2),0,1)
zen=np.array([.11,.055,.32]);hor=np.zeros((h,w,3));hor[:,:,0]=.52+.40*warm;hor[:,:,1]=.19+.20*warm;hor[:,:,2]=.31-.15*warm
blend=np.clip(up*6,0,1)**.7;rgb=hor*(1-blend[:,:,None])+zen*blend[:,:,None];cloud=.038*np.sin(az*13+el*31+2*np.sin(az*4))*np.sin(el*77+az*7)*np.exp(-((el-.17)/.22)**2);rgb+=cloud[:,:,None]*np.array([1,.52,.32]);rgba=np.concatenate([np.clip(rgb,0,1),np.ones((h,w,1))],axis=-1).astype('float32')
im=bpy.data.images.get('Original orange violet sunset sky');im.pixels.foreach_set(rgba.ravel());im.update();im.filepath_raw=str(ROOT/'textures'/'sunset-sky.png');im.file_format='PNG';im.save();im.pack()
# Add leaflets between the originals. Shared geometry updates all palms, keeps instancing.
if not root.get('palm_foliage_revision_2'):
    master=bpy.data.objects['Detailed coconut palm / linked master'];old=master.data;verts=[tuple(v.co) for v in old.vertices];faces=[tuple(p.vertices) for p in old.polygons];mi=[p.material_index for p in old.polygons];smooth=[p.use_smooth for p in old.polygons];materials=list(old.materials)
    original=np.linspace(.1,.98,19);ts=(original[:-1]+original[1:])*.5
    for j in range(11):
        a=j*math.tau/11+.13*math.sin(j*1.4);d=Vector((math.cos(a),math.sin(a),0));side=Vector((-d.y,d.x,0));base=Vector((.5,.16,8.12));length=3.4+.6*math.sin(j*2.3)
        matindex=next(i for i,m in enumerate(materials) if m.name=='Palm leaflet '+str(j%3))
        for t in ts:
            p=base+d*(length*t)+Vector((0,0,.85*math.sin(t*math.pi)-1.35*t*t));ll=(.15+.86*math.sin(t*math.pi)**.65)*(1-.2*t)
            for s in [-1,1]:
                tip=p+side*s*ll-d*(.22+.27*t)+Vector((0,0,-.20-.18*t));mid=p.lerp(tip,.45);wid=.075*(1-t*.6);k=len(verts)
                verts.extend([tuple(p-d*.027),tuple(mid+d*wid+Vector((0,0,.035))),tuple(tip),tuple(mid-d*wid-Vector((0,0,.02)))])
                faces.extend([(k,k+1,k+2),(k,k+2,k+3)]);mi.extend([matindex,matindex]);smooth.extend([True,True])
    me=bpy.data.meshes.new('Detailed coconut palm / dense compound leaflets');me.from_pydata(verts,[],faces)
    for m in materials:me.materials.append(m)
    for p,i,sm in zip(me.polygons,mi,smooth):p.material_index=i;p.use_smooth=sm
    me.update();changed=0
    for o in C.all_objects:
        if o.type=='MESH' and o.data==old:o.data=me;changed+=1
    root['palm_foliage_revision_2']=True;root['palm_frond_leaflet_pairs']=37
    print('PALM_FOLIAGE_DENSIFIED',changed,'palms',flush=True)
root['sunset_palette_revision']='Orange horizon / violet visible upper sky'
save_export('world',C)
print('SKY_FOLIAGE_POLISH_COMPLETE',flush=True)
