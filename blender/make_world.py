"""Original coastal world. Export only environment; append circuit/buggy for previews."""
import sys, math, json, random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
C=reset('SUNSET_COAST_WORLD_ASSET');root=empty('SUNSET_COAST_WORLD__ROOT',C)
root['asset']='Original sunset coastline / local baked PBR images / no downloads'
meta=json.loads((ROOT/'track-centerline.json').read_text())
samples=meta['samples'];N=len(samples);L=meta['length_m'];xy=np.array([p['position'][:2] for p in samples]);zz=np.array([p['position'][2] for p in samples]);tangent=np.array([p['tangent'][:2] for p in samples]);left=np.column_stack([-tangent[:,1],tangent[:,0]]);banks=np.array([p['bank_rad'] for p in samples]);bridges=np.array([p['bridge'] for p in samples])
white=mat('Ivory enamel',(.80,.80,.71),.12,.57)
black=mat('Architectural graphite',(.026,.041,.05),.6,.42)
steel=mat('Brushed stainless architecture',(.42,.48,.49),.85,.34)
teal=mat('APEX teal enamel',(.025,.38,.43),.35,.38)
orange=mat('Sunset vermilion',(.82,.15,.018),.36,.42)
concrete=mat('Board-marked coastal concrete',(.39,.36,.30),0,.92)
glass=mat('Tinted pit glazing',(.044,.105,.14),.62,.16)
wood=mat('Weathered beach timber',(.27,.16,.083),0,.88)
light=mat('Warm LED diffuser',(1,.72,.36),.05,.25,4)
foam=mat('Aerated sea foam',(.60,.77,.72),0,.80)
# Terrain footprint includes a real open bay under the bridge.
def coast_distance(x,y):
    a=np.arctan2((y+5)/224,(x+20)/240)
    radial=np.sqrt(((x+20)/240)**2+((y+5)/224)**2)
    outer=(1+.018*np.sin(a*7)+.013*np.cos(a*11)-radial)*220
    bay=(np.sqrt(((x-213)/95)**2+((y-55)/74)**2)-1)*74
    return np.minimum(outer,bay)
def base_h(x,y):
    d=np.maximum(coast_distance(x,y),0)
    return .20+5.0*(1-np.exp(-d/14))+9*np.exp(-(((x+38)/88)**2+((y-16)/95)**2))+.42*np.sin(x*.053)*np.cos(y*.043)*(1-np.exp(-d/10))
def ground_info(x,y):
    ds=np.sum((xy-np.array((x,y)))**2,axis=1);i=int(np.argmin(ds));d=math.sqrt(float(ds[i]));h=float(base_h(x,y))
    if not bridges[i]:
        off=float(np.dot(np.array((x,y))-xy[i],left[i]));target=zz[i]+off*math.tan(banks[i])-.29
        w=math.exp(-(d/18)**4);h=h*(1-w)+target*w
    return h,d,i
# Locally baked sand/soil detail; a PBR normal accompanies each base-colour image.
def texture_mat(name,base,seed,rough=.9):
    rng=np.random.default_rng(seed);n=512;noise=rng.normal(0,.036,(n,n));yy,xx=np.mgrid[:n,:n]
    noise+=.018*np.sin(xx*.08+np.sin(yy*.04)*3)
    arr=np.ones((n,n,4),np.float32)
    for k,b in enumerate(base):arr[:,:,k]=np.clip(b+noise,.01,1)
    im=bpy.data.images.new(name+' basecolor',width=n,height=n,alpha=False);im.pixels.foreach_set(arr.ravel());im.filepath_raw=str(ROOT/'textures'/(name+'-basecolor.png'));im.file_format='PNG';im.save();im.pack()
    dy,dx=np.gradient(noise);norm=np.stack([-dx*3,-dy*3,np.ones_like(dx)],axis=-1);norm/=np.linalg.norm(norm,axis=-1,keepdims=True)
    arr[:,:,:3]=norm*.5+.5
    ni=bpy.data.images.new(name+' normal',width=n,height=n,alpha=False);ni.colorspace_settings.name='Non-Color';ni.pixels.foreach_set(arr.ravel());ni.filepath_raw=str(ROOT/'textures'/(name+'-normal.png'));ni.file_format='PNG';ni.save();ni.pack()
    m=mat(name,(*base,1),0,rough);nd=m.node_tree.nodes;lk=m.node_tree.links;p=nd['Principled BSDF'];tx=nd.new('ShaderNodeTexImage');tx.image=im;lk.new(tx.outputs['Color'],p.inputs['Base Color']);tx=nd.new('ShaderNodeTexImage');tx.image=ni;nm=nd.new('ShaderNodeNormalMap');nm.inputs['Strength'].default_value=.5;lk.new(tx.outputs['Color'],nm.inputs['Color']);lk.new(nm.outputs['Normal'],p.inputs['Normal']);return m
sand=texture_mat('Original beach sand',(.58,.43,.26),17)
soil=texture_mat('Original coastal soil',(.25,.22,.105),27)
grass=texture_mat('Original dry coastal grass',(.20,.255,.11),37)
# Grid height computation uses bounded NumPy batches to avoid a large allocation.
G=177;xs=np.linspace(-275,250,G);ys=np.linspace(-250,240,G);gx,gy=np.meshgrid(xs,ys);flat=np.column_stack([gx.ravel(),gy.ravel()]);heights=np.array(base_h(flat[:,0],flat[:,1]));nearest=np.empty(len(flat),int);rd=np.empty(len(flat))
for a in range(0,len(flat),256):
    pts=flat[a:a+256];ds=np.sum((pts[:,None,:]-xy[None,:,:])**2,axis=2);ind=np.argmin(ds,axis=1);d=np.sqrt(ds[np.arange(len(pts)),ind]);nearest[a:a+len(pts)]=ind;rd[a:a+len(pts)]=d
    off=np.sum((pts-xy[ind])*left[ind],axis=1);target=zz[ind]+off*np.tan(banks[ind])-.29;w=np.exp(-(d/18)**4)*(~bridges[ind]);heights[a:a+len(pts)]=heights[a:a+len(pts)]*(1-w)+target*w
cd=coast_distance(flat[:,0],flat[:,1]);verts=[(float(p[0]),float(p[1]),float(h)) for p,h in zip(flat,heights)];faces=[];uv=[];face_mats=[]
for j in range(G-1):
    for i in range(G-1):
        k=j*G+i;ids=[k,k+1,k+G+1,k+G]
        if min(cd[ids])<-.45:continue
        faces.append(tuple(ids));uv.append([(float(flat[v,0]/9),float(flat[v,1]/9)) for v in ids]);d=float(np.mean(cd[ids]));near=float(np.mean(rd[ids]));face_mats.append(0 if d<11 else (1 if near<16 or d<26 else 2))
land=mesh('Sculpted island / road-conforming embankments',verts,faces,C,sand,root,True,uv);land.data.materials.append(soil);land.data.materials.append(grass)
for p,m in zip(land.data.polygons,face_mats):p.material_index=m
# Ocean with real swells and an exported fine wave normal.
water=mat('Ocean | copper teal reflection',(.025,.15,.17),.30,.20)
p=water.node_tree.nodes['Principled BSDF'];p.inputs['Coat Weight'].default_value=.32;p.inputs['IOR'].default_value=1.333
n=512;yy,xx=np.mgrid[:n,:n];phase=xx*math.tau/52+np.sin(yy*math.tau/170)*.8;hh=.5*np.sin(phase)+.25*np.sin((xx+yy*.6)*math.tau/19)+.08*np.sin(yy*math.tau/7);dy,dx=np.gradient(hh);nm=np.stack([-dx,-dy,np.ones_like(dx)],axis=-1);nm/=np.linalg.norm(nm,axis=-1,keepdims=True);rgba=np.concatenate([nm*.5+.5,np.ones((n,n,1))],axis=-1).astype('float32')
im=bpy.data.images.new('Original ocean ripple normal',width=n,height=n,alpha=False);im.colorspace_settings.name='Non-Color';im.pixels.foreach_set(rgba.ravel());im.filepath_raw=str(ROOT/'textures'/'ocean-normal.png');im.file_format='PNG';im.save();im.pack()
nd=water.node_tree.nodes;lk=water.node_tree.links;tx=nd.new('ShaderNodeTexImage');tx.image=im;normal=nd.new('ShaderNodeNormalMap');normal.inputs['Strength'].default_value=.65;lk.new(tx.outputs['Color'],normal.inputs['Color']);lk.new(normal.outputs['Normal'],p.inputs['Normal'])
O=161;v=[];f=[];uv=[]
for j in range(O):
    for i in range(O):
        x=-1100+i*2200/(O-1);y=-1100+j*2200/(O-1);h=-.12+.15*math.sin(x*.11+y*.041)+.07*math.sin(y*.23-x*.06);v.append((x,y,h))
for j in range(O-1):
    for i in range(O-1):
        k=j*O+i;ids=(k,k+1,k+O+1,k+O);f.append(ids);uv.append([(v[q][0]/45,v[q][1]/45) for q in ids])
mesh('Ocean actual rolling wave mesh',v,f,C,water,root,True,uv)
# Broken lines of foamy shore wash follow both the outer coast and the bridge bay.
def foam_strip(points,width):
    v=[];f=[]
    for i,p in enumerate(points):
        if i==0:d=Vector(points[1])-Vector(p)
        else:d=Vector(p)-Vector(points[i-1])
        d.z=0;d.normalize();side=Vector((-d.y,d.x,0));p=Vector(p)
        w=width*(.65+.35*math.sin(i*1.71));v.extend([tuple(p-side*w*.5),tuple(p+side*w*.5)])
    for i in range(len(points)-1):f.append((i*2,i*2+1,i*2+3,i*2+2))
    return mesh('Irregular breaking shore foam',v,f,C,foam,root,True)
pts=[]
for a in np.linspace(0,math.tau,361):
    r=1+.018*math.sin(a*7)+.013*math.cos(a*11);x=-20+240*r*math.cos(a);y=-5+224*r*math.sin(a)
    if ((x-213)/95)**2+((y-55)/74)**2>1.01:pts.append((x,y,.10+.03*math.sin(a*61)))
    elif len(pts)>2:foam_strip(pts,1.9);pts=[]
if len(pts)>2:foam_strip(pts,1.9)
pts=[]
for a in np.linspace(0,math.tau,241):
    x=213+95*math.cos(a);y=55+74*math.sin(a)
    if (((x+20)/240)**2+((y+5)/224)**2)<.98:pts.append((x,y,.10+.025*math.sin(a*47)))
    elif len(pts)>2:foam_strip(pts,1.5);pts=[]
if len(pts)>2:foam_strip(pts,1.5)
# Palm template: curved tapered bark trunk, compound fronds, coconuts and crownshaft.
bark=mat('Palm bark warm fibrous',(.255,.15,.072),0,.94)
leafm=[mat('Palm leaflet '+str(i),col,0,.66) for i,col in enumerate([(.095,.23,.065),(.16,.30,.085),(.22,.34,.10)])]
coconut=mat('Coconut shell',(.13,.073,.034),0,.9)
PC=collection('PALM_PROTOTYPE_BUILD__REMOVED_AFTER_JOIN')
def join_parts(objs,name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:o.select_set(True)
    bpy.context.view_layer.objects.active=objs[0];bpy.ops.object.join();o=bpy.context.object;o.name=name
    bpy.ops.object.transform_apply(location=True,rotation=True,scale=True);link(o,C,root);return o
parts=[]
seg=24;sections=23;v=[];f=[]
for j in range(sections):
    z=j*8/(sections-1);cx=.5*(z/8)**2;cy=.24*math.sin(z*.3);r=.25-.12*z/8
    for k in range(seg):
        a=k*math.tau/seg;rr=r*(1+.10*math.sin(j*3.2));v.append((cx+rr*math.cos(a),cy+rr*math.sin(a),z))
for j in range(sections-1):
    for k in range(seg):f.append((j*seg+k,j*seg+(k+1)%seg,(j+1)*seg+(k+1)%seg,(j+1)*seg+k))
parts.append(mesh('Ringed curved coconut trunk',v,f,PC,bark,smooth=True))
for j in range(18):parts.append(ring('Palm leaf scar ring',(.5*((j*.44)/8)**2,.24*math.sin(j*.44*.3),j*.44),.25-.12*j*.44/8,.011,bark,PC,n=20,m=5))
parts.append(uv_sphere('Green crownshaft',(.5,.16,7.97),(.21,.21,.52),leafm[1],PC,seg=20,rings=10))
for a in np.linspace(0,math.tau,6,endpoint=False):parts.append(uv_sphere('Coconut cluster',(.5+.28*math.cos(a),.16+.28*math.sin(a),7.67),(.14,.12,.17),coconut,PC,seg=12,rings=8))
for j in range(11):
    a=j*math.tau/11+.13*math.sin(j*1.4);d=Vector((math.cos(a),math.sin(a),0));side=Vector((-d.y,d.x,0));base=Vector((.5,.16,8.12));length=3.4+.6*math.sin(j*2.3)
    def frond(t):return base+d*(length*t)+Vector((0,0,.85*math.sin(t*math.pi)-1.35*t*t))
    parts.append(tube('Curved frond rachis',[tuple(frond(t)) for t in np.linspace(0,1,14)],.021,leafm[0],PC,sides=6))
    v=[];f=[]
    for t in np.linspace(.1,.98,19):
        p=frond(float(t));ll=(.15+.86*math.sin(t*math.pi)**.65)*(1-.2*t)
        for s in [-1,1]:
            tip=p+side*s*ll-d*(.22+.27*t)+Vector((0,0,-.20-.18*t));mid=p.lerp(tip,.45);wid=.048*(1-t*.6);k=len(v)
            v.extend([tuple(p-d*.027),tuple(mid+d*wid+Vector((0,0,.035))),tuple(tip),tuple(mid-d*wid-Vector((0,0,.02)))])
            f.extend([(k,k+1,k+2),(k,k+2,k+3)])
    parts.append(mesh('Paired narrow palm leaflets',v,f,PC,leafm[j%3],smooth=True))
palm=join_parts(parts,'Detailed coconut palm / linked master')
# Intentional palms along verges and natural, non-repeating inland groves.
positions=[(-93,-145),(-50,-137),(-4,-133),(44,-137),(89,-143),(-130,-160),(-150,-115),(127,-125),(82,-52),(-114,88),(-160,66)]
rng=random.Random(707)
while len(positions)<55:
    x=rng.uniform(-196,166);y=rng.uniform(-180,172);h,d,i=ground_info(x,y)
    if coast_distance(x,y)>14 and d>19 and not (-105<x<50 and -167<y<-119):positions.append((x,y))
for k,(x,y) in enumerate(positions):
    o=palm if k==0 else bpy.data.objects.new('Coconut palm %02d'%k,palm.data)
    if k:C.objects.link(o);o.parent=root
    h,_,_=ground_info(x,y);o.location=(x,y,h-.08);sc=rng.uniform(.80,1.25);o.scale=(sc,sc,sc*rng.uniform(.88,1.15));o.rotation_euler[2]=rng.uniform(0,math.tau)
bpy.data.collections.remove(PC)
# Eroded rocks, with smooth irregular geometry and material variation.
rockm=[mat('Sea cliff granite '+str(i),c,0,.91) for i,c in enumerate([(.29,.26,.22),(.38,.33,.27),(.22,.23,.22)])]
rockmasters=[]
for k in range(3):
    o=uv_sphere('Eroded granite master '+str(k),(0,0,0),(1,1,1),rockm[k],C,root,20,12)
    for v in o.data.vertices:
        n=v.co.normalized();fac=1+.13*math.sin(v.co.x*8+k)+.10*math.sin(v.co.y*11-v.co.z*8);v.co*=fac
    rockmasters.append(o)
for k in range(105):
    a=rng.uniform(0,math.tau);r=rng.uniform(.84,.98);x=-20+240*r*math.cos(a);y=-5+224*r*math.sin(a);h,d,i=ground_info(x,y)
    if coast_distance(x,y)<0 or d<12:continue
    o=rockmasters[k] if k<3 else bpy.data.objects.new('Shore weathered boulder',rockmasters[k%3].data)
    if k>=3:C.objects.link(o);o.parent=root
    o.location=(x,y,h-.4);sc=rng.uniform(.6,2.1);o.scale=(sc*1.45,sc,sc*.7);o.rotation_euler=(.15,.2,rng.uniform(0,math.tau))
# Circuit facilities, using an explicit local track frame at the southern straight.
start_i=int(meta['start_finish_s_m']/L*N);d=Vector((*tangent[start_i],0));nleft=Vector((*left[start_i],0));origin=Vector(samples[start_i]['position']);yaw=math.atan2(d.y,d.x)
def lp(a,b,h=0):return tuple(origin+d*a+nleft*b+Vector((0,0,h)))
def archbox(name,a,b,h,size,material,r=.04):
    o=box(name,lp(a,b,h),size,material,C,root,r);o.rotation_euler[2]=yaw;return o
# Pit apron follows the level start straight, with a separate safety strip.
apron=archbox('Pit apron / textured paving',-13,20,-.12,(86,21,.21),concrete,.025)
for a in np.arange(-49,29,8):
    rod('Pit apron lane stripe',lp(float(a),12,.01),lp(float(a)+4,12,.01),.06,white,C,root,8)
# Articulated pit building shell, five inset service bays, upper glazing and roof terrace.
archbox('Pit lower service block',-13,34,2.1,(68,15,4.3),concrete,.13)
archbox('Pit upper graphite fascia',-13,34,5.4,(69,15.5,2.35),black,.11)
archbox('Pit roof overhang',-13,33.6,6.85,(73,18.0,.26),white,.09)
for k in range(6):
    a=-41+k*11.1
    archbox('Inset roller garage door',a,26.42,1.85,(8.1,.08,3.4),black,.025)
    for j in range(12):archbox('Door horizontal steel slat',a,26.35,.40+j*.255,(7.9,.045,.08),steel,.009)
    archbox('Pit bay colour header',a,26.23,3.95,(9.2,.17,.40),teal if k%2 else orange,.018)
    for side in [-1,1]:archbox('Garage jamb',a+side*4.55,26.20,1.93,(.23,.35,3.9),white,.025)
    pos=Vector(lp(a,26.18,3.95));rot=(math.pi/2,0,yaw)
    # Front looks toward negative local B; text local X follows local A.
    text3d('Pit bay number','%02d'%(k+1),tuple(pos),.27,white,C,root,rot,.002)
for a in np.arange(-44,20,3.2):
    archbox('Upper panoramic glazing',float(a),26.20,5.35,(2.90,.07,1.65),glass,.018)
    archbox('Glazing mullion',float(a)+1.55,26.11,5.35,(.08,.16,1.84),steel,.006)
archbox('Pit balcony projecting slab',-13,24.8,4.25,(69,3.1,.19),white,.04)
rod('Pit balcony handrail',lp(-47,23.3,5.26),lp(21,23.3,5.26),.042,steel,C,root)
for a in np.arange(-47,22,3):rod('Balcony stanchion',lp(float(a),23.3,4.3),lp(float(a),23.3,5.26),.03,steel,C,root)
# Roof communications / HVAC with actual slats and ducts.
for a in [-35,-12,10]:
    archbox('Rooftop HVAC unit',a,35,7.6,(3.3,4.3,1.4),steel,.09)
    for j in range(9):archbox('HVAC louvre',a-1.2+j*.3,32.80,7.6,(.08,.05,.93),black,.004)
rod('Pit race control antenna',lp(15,36,6.9),lp(15,36,13.2),.055,steel,C,root)
for k in range(3):rod('Race control antenna crosspiece',lp(14,36,10+k),lp(16,36,10+k),.02,steel,C,root)
# Fascia logo and faceted cloth-style awnings.
rot=(math.pi/2,0,yaw)
text3d('Pit SUNSET APEX GP','SUNSET APEX GP',lp(-13,25.99,6.4),1.15,white,C,root,rot,.006)
for a in [-35,-13,9]:
    v=[lp(a-7,26.0,4.1),lp(a+7,26.0,4.1),lp(a+7,21.8,3.8),lp(a-7,21.8,3.8)]
    mesh('Pit awning canopy',v,[(0,1,2,3)],C,teal,root)
    for b in [-6.5,6.5]:rod('Awning diagonal bracket',lp(a+b,26,2.7),lp(a+b,21.8,3.8),.04,steel,C,root)
# Tribunes: individual seats, scaffold, stair aisles, tensile roof and crowds.
seatcols=[mat('Seat '+str(k),c,0,.42) for k,c in enumerate([(.025,.34,.39),(.84,.20,.035),(.81,.79,.64)])]
row0_b=-24.0;rows=7;cols=46
for row in range(rows):
    archbox('Grandstand concrete tier',-7,row0_b-row*1.00,.12+row*.49,(55,1.0,.25),concrete,.025)
for a in [-33,-19,-5,9,20]:
    for b in [row0_b-1,row0_b-6]:
        rod('Grandstand steel column',lp(a,b,-1.2),lp(a,b,7.2),.12,steel,C,root)
    rod('Grandstand diagonal scaffold',lp(a,row0_b,-.5),lp(a,row0_b-7,5.8),.09,steel,C,root)
# A shaped seat shell is a single reused mesh, with rounded ergonomic profile.
sv=[(-.24,-.25,0),(.24,-.25,0),(.24,.25,0),(-.24,.25,0),(-.25,-.28,.10),(.25,-.28,.10),(.25,.24,.10),(-.25,.24,.10),(-.25,-.29,.65),(.25,-.29,.65),(.22,-.39,.73),(-.22,-.39,.73)]
sf=[(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0),(4,8,9,5),(8,11,10,9),(4,0,11,8),(5,9,10,1),(0,1,10,11)]
seatmesh=[]
for k in range(3):
    me=bpy.data.meshes.new('Ergonomic stadium seat '+str(k));me.from_pydata(sv,[],sf);me.materials.append(seatcols[k]);me.update();seatmesh.append(me)
seat_locations=[]
for row in range(rows):
    for col in range(cols):
        a=-32+col*1.10
        if 17<col<20 or col in [0,45]:continue
        b=row0_b-row;h=.43+row*.49
        o=bpy.data.objects.new('Stadium moulded seat',seatmesh[(row+col//7)%3]);C.objects.link(o);o.parent=root;o.location=lp(a,b,h);o.rotation_euler[2]=yaw
        seat_locations.append((a,b,h))
# Stairs and front rail with intermediate bars.
for j in range(14):archbox('Grandstand central stair',-11.7,row0_b-j*.5,.08+j*.245,(2.3,.51,.20),white,.015)
for h in [.8,1.2]:rod('Grandstand safety handrail',lp(-34,row0_b+1,h),lp(21,row0_b+1,h),.035,steel,C,root)
for a in np.arange(-34,22,2):rod('Grandstand railing upright',lp(float(a),row0_b+1,0),lp(float(a),row0_b+1,1.2),.025,steel,C,root)
rv=[];rf=[]
for i,a in enumerate(np.linspace(-37,23,25)):
    for b in np.linspace(row0_b+1.5,row0_b-8,8):
        h=7.0+.014*(b-row0_b-2)**2+.45*math.cos(a*.1);rv.append(lp(float(a),float(b),h))
for i in range(24):
    for j in range(7):rf.append((i*8+j,(i+1)*8+j,(i+1)*8+j+1,i*8+j+1))
roof=mesh('Curved tensile grandstand canopy',rv,rf,C,white,root,True);so=roof.modifiers.new('Canopy thickness','SOLIDIFY');so.thickness=.07
for a in [-36,-22,-8,6,22]:
    pts=[]
    for b in np.linspace(row0_b+1.5,row0_b-8,12):pts.append(lp(a,float(b),7.0+.014*(b-row0_b-2)**2+.45*math.cos(a*.1)-.11))
    tube('Arched canopy steel rib',pts,.09,teal,C,root,10)
# Five original cheering spectator meshes. Only distant static crowd, no animation claimed.
skinm=[mat('Spectator skin '+str(k),c,0,.8) for k,c in enumerate([(.48,.26,.14),(.76,.47,.28),(.29,.14,.08),(.87,.62,.44),(.61,.36,.20)])]
shirtm=[mat('Spectator shirt '+str(k),c,0,.85) for k,c in enumerate([(.07,.35,.44),(.85,.23,.05),(.67,.65,.54),(.28,.08,.36),(.08,.12,.20)])]
pants=mat('Crowd denim',(.035,.065,.095),0,.93);hair=mat('Crowd dark hair',(.028,.019,.016),0,.95)
people=[]
TP=collection('PEOPLE_PROTOTYPES__REMOVED_AFTER_JOIN')
for k in range(5):
    parts=[]
    parts.append(uv_sphere('Shirt torso',(0,0,.98),(.20,.12,.32),shirtm[k],TP,seg=16,rings=10))
    parts.append(uv_sphere('Spectator head',(0,0,1.43),(.12,.11,.15),skinm[k],TP,seg=16,rings=10))
    parts.append(uv_sphere('Spectator hair',(0,-.015,1.51),(.123,.115,.085),hair,TP,seg=12,rings=8))
    for s in [-1,1]:
        parts.append(tube('Jeans leg',[(s*.095,0,.79),(s*.10,.13,.48),(s*.11,.17,.18)],.066,pants,TP,sides=8))
        parts.append(uv_sphere('Crowd shoe',(s*.11,.23,.13),(.074,.14,.06),black,TP,seg=12,rings=8))
        arm=[(s*.17,0,1.17),(s*.28,.01,1.28+(k%2)*.24),(s*.31,.02,1.47+(k%2)*.23)]
        parts.append(tube('Cheering raised arm',arm,.044,skinm[k],TP,sides=8))
        parts.append(uv_sphere('Raised hand',arm[-1],(.048,.036,.055),skinm[k],TP,seg=10,rings=6))
    people.append(join_parts(parts,'Cheering spectator master '+str(k)))
for k,(a,b,h) in enumerate(seat_locations):
    if rng.random()>.69:continue
    o=people[k] if k<5 else bpy.data.objects.new('Static grandstand spectator',people[k%5].data)
    if k>=5:C.objects.link(o);o.parent=root
    o.location=lp(a,b+.02,h-.16);o.rotation_euler[2]=yaw+rng.uniform(-.16,.16);sc=rng.uniform(.87,1.06);o.scale=(sc,sc,sc)
# Ensure every master is visibly placed (not left at world origin).
for k,o in enumerate(people):
    a,b,h=seat_locations[k*9];o.location=lp(a,b,h-.16);o.rotation_euler[2]=yaw
bpy.data.collections.remove(TP)
# Safety tire stacks and articulated cones at pit entry.
trubber=mat('Track barrier rubber',(.025,.030,.031),0,.91)
for a in [-52,28]:
    for b in [11,12,13]:
        for j in range(3):ring('Pit safety stacked tire',lp(a,b,.25+j*.35),.40,.15,trubber,C,root,n=28,m=10)
for a in np.arange(-53,31,8):
    x,y,z=lp(float(a),10,.34);bpy.ops.mesh.primitive_cone_add(vertices=20,radius1=.24,radius2=.055,depth=.65,location=(x,y,z));o=bpy.context.object;o.name='Safety cone';o.data.materials.append(orange);link(o,C,root);box('Cone square rubber base',(x,y,z-.34),(.54,.54,.07),black,C,root,.04)
# Bent-arm LED circuit poles are reused as linked meshes.
LP=collection('LIGHT_POLE_PROTOTYPE__REMOVED_AFTER_JOIN');parts=[]
parts.append(tube('Curved coastal lighting pole',[(0,0,0),(0,0,8.3),(0,.12,9.3),(0,.6,9.8),(0,2.4,9.8)],.075,steel,LP,sides=12))
parts.append(box('LED luminaire shell',(0,2.40,9.73),(.52,1.1,.16),black,LP,radius=.07))
parts.append(box('LED luminaire diffuser',(0,2.40,9.64),(.40,.92,.025),light,LP,radius=.025))
parts.append(box('Pole base',(0,0,.12),(.65,.65,.25),concrete,LP,radius=.055))
pole=join_parts(parts,'Curved LED track pole master')
for k,s in enumerate(np.arange(0,L,43)):
    i=int(s/L*N)%N;side=-1 if k%2 else 1;pos=np.array(samples[i]['position']);pos[:2]+=left[i]*side*12.2
    o=pole if k==0 else bpy.data.objects.new('Coastal track LED pole',pole.data)
    if k:C.objects.link(o);o.parent=root
    
    if bridges[i]:
        pos[:2]=xy[i]+left[i]*side*7.55;pos[2]=zz[i]+side*7.55*math.tan(banks[i])
    else:pos[2]=ground_info(float(pos[0]),float(pos[1]))[0]-.02
    o.location=tuple(pos);o['road_sample']=i;inward=-left[i]*side;o.rotation_euler[2]=math.atan2(inward[1],inward[0])-math.pi/2
bpy.data.collections.remove(LP)
# Sunset sky is a local equirectangular image on a non-shadowing sphere.
w,h=1536,768;u=np.linspace(-math.pi,math.pi,w);v=np.linspace(-math.pi/2,math.pi/2,h);az,el=np.meshgrid(u,v);warm=np.exp(-((np.angle(np.exp(1j*(az-.12))))/1.20)**2);up=np.clip(el/(math.pi/2),0,1)
zen=np.array([.11,.055,.32]);hor=np.zeros((h,w,3));hor[:,:,0]=.52+.40*warm;hor[:,:,1]=.19+.20*warm;hor[:,:,2]=.31-.15*warm
blend=np.clip(up*6,0,1)**.7;rgb=hor*(1-blend[:,:,None])+zen*blend[:,:,None]
cloud=.038*np.sin(az*13+el*31+2*np.sin(az*4))*np.sin(el*77+az*7)*np.exp(-((el-.17)/.22)**2);rgb+=cloud[:,:,None]*np.array([1,.52,.32]);rgba=np.concatenate([np.clip(rgb,0,1),np.ones((h,w,1))],axis=-1).astype('float32')
skyim=bpy.data.images.new('Original orange violet sunset sky',width=w,height=h,alpha=False);skyim.pixels.foreach_set(rgba.ravel());skyim.filepath_raw=str(ROOT/'textures'/'sunset-sky.png');skyim.file_format='PNG';skyim.save();skyim.pack()
skym=mat('Sunset sky / original image',(.5,.2,.3),0,1,.7);nd=skym.node_tree.nodes;lk=skym.node_tree.links;p=nd['Principled BSDF'];tx=nd.new('ShaderNodeTexImage');tx.image=skyim;p.inputs['Base Color'].default_value=(0,0,0,1);lk.new(tx.outputs['Color'],p.inputs['Emission Color']);p.inputs['Emission Strength'].default_value=.95
sky=uv_sphere('Sky sphere / inward visible / disable runtime shadows',(0,0,0),(1500,1500,1500),skym,C,root,64,32);sky.visible_shadow=False
# Make UV orientation explicit: sun halo points east, matching chase camera direction.
sunmat=mat('Setting sun disc',(1,.32,.04),0,1,12)
sundisc=uv_sphere('Visible setting sun',(1240,150,70),(28,28,28),sunmat,C,root,32,16);sundisc.visible_shadow=False
# Render lighting is separate from exported mesh assets.
s=bpy.data.lights.new('Sunset low sun','SUN');s.energy=3.1;s.color=(1,.49,.23);s.angle=.06;so=bpy.data.objects.new('Sunset low sun',s);bpy.context.scene.collection.objects.link(so);so.rotation_euler=Vector((-1,-.16,-.22)).to_track_quat('-Z','Y').to_euler()
bpy.context.scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.20,.23,.42,1);bpy.context.scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.65
area('Soft violet sky',(-40,-70,160),(0,0,0),190000,(.52,.62,1),240)
# Append visual assets for the actual circuit/chase .blend previews; excluded from world.glb.
for filename,colname in [('track.blend','SUNSET_COAST_CIRCUIT_ASSET'),('buggy.blend','BUGGY_07_ASSET')]:
    with bpy.data.libraries.load(str(ROOT/filename),link=False) as (src,dst):dst.collections=[colname]
    for col in dst.collections:
        if col:bpy.context.scene.collection.children.link(col)
car=bpy.data.objects.get('APEX_07__SPEED__ROOT')
ci=int((meta['start_finish_s_m']-21)/L*N)%N;carpos=Vector(samples[ci]['position']);cd=Vector((*tangent[ci],0));cl=Vector((*left[ci],0));car.location=carpos+Vector((0,0,.02));car.rotation_euler[2]=math.atan2(cd.y,cd.x)-math.pi/2
# The suspension and wheels keep the same meter scale as the asphalt.
camera('SUNSET APEX GP / actual rear chase',tuple(carpos-cd*7.3+cl*.25+Vector((0,0,3.0))),tuple(carpos+cd*9.5+Vector((0,0,1.25))),31)
# Only the environment selection goes to the world export.
save_export('world',C)
(ROOT/'world-metadata.json').write_text(json.dumps({'asset':'SUNSET COAST WORLD','palm_count':len(positions),'grandstand_rows':rows,'seat_count':len(seat_locations),'crowd':'Original static cheering spectator meshes','sky':'Local original baked equirectangular texture; disable castShadow for sky sphere in runtime','ocean':'Static real displaced wave geometry plus normal map. Runtime animation NOT IMPLEMENTED.','world_glb_contains':'Environment only. world.blend includes separate track and one buggy collection for previews.','licensing':'All geometry and image pixels generated originally in these Python scripts; built-in Blender font for lettering.'},indent=2))
if '--no-render' not in sys.argv:
    render('chase-sunset-coast.png',1440,900,20)
    camera('Coastal circuit aerial',(-375,-480,400),(-10,-5,0),43)
    render('world-aerial.png',1440,1050,16)
print('WORLD_BUILD_COMPLETE',flush=True)
