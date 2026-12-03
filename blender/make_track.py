"""Original 12-turn coastal circuit, with genuine 3D road, camber and bridge."""
import sys, math, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from mathutils import Matrix
C=reset('SUNSET_COAST_CIRCUIT_ASSET')
root=empty('SUNSET_COAST_CIRCUIT__ROOT',C)
root['turn_count']=12;root['road_width_m']=13.2;root['centerline_file']='track-centerline.json'
root['units']='meters';root['render_geometry_is_collision_surface']=True
asphalt=image_materials()
concrete=mat('Bridge deck / salt weathered concrete',(.39,.38,.35),0,.90)
white=mat('Warm white road paint',(.83,.84,.74),0,.70)
orange=mat('Vermilion kerb paint',(.79,.13,.025),0,.65)
steel=mat('Galvanised coastal guardrail',(.39,.44,.45),.78,.40)
black=mat('Gantry graphite',(.024,.033,.043),.64,.38)
teal=mat('APEX turquoise signage',(.024,.40,.45),.28,.42)
amber=mat('Reflective amber',(.96,.35,.035),.1,.36)
light=mat('Sign lettering',(.99,.89,.65),.1,.38,.18)
# Exactly twelve intentional circular fillets separated by straights.
P=np.array([(85,-180),(110,-95),(220,-65),(95,-35),(165,120),(55,180),(-25,95),(-120,165),(-205,65),(-155,-50),(-205,-130),(-105,-180)],float)
names=['Cinder Right','Sunset Climb','Banked Hairpin','Lagoon Left','Ocean Bridge','Lookout Bend','Bumpy Coast','Palm Switch','Dip Valley','Chicane Entry','Chicane Exit','Last Light']
radii=[27,24,16,28,31,30,28,29,32,24,25,28]
fillets=[]
for i,p in enumerate(P):
    prev=P[i-1];nxt=P[(i+1)%12];a=p-prev;b=nxt-p;la=np.linalg.norm(a);lb=np.linalg.norm(b);u=a/la;v=b/lb
    angle=math.atan2(u[0]*v[1]-u[1]*v[0],np.dot(u,v));sign=1 if angle>0 else -1
    trim=min(radii[i]*math.tan(abs(angle)/2),.43*la,.43*lb)
    radius=trim/math.tan(abs(angle)/2);start=p-u*trim;end=p+v*trim;center=start+sign*np.array([-u[1],u[0]])*radius
    fillets.append((start,end,center,radius,angle,sign))
raw=[];apices=[]
for i,(a,b,c,r,angle,sign) in enumerate(fillets):
    prev=fillets[i-1][1];distance=np.linalg.norm(a-prev)
    for t in np.linspace(0,1,max(2,int(distance/.9)),endpoint=False):raw.append(prev*(1-t)+a*t)
    a0=math.atan2(a[1]-c[1],a[0]-c[0]);count=max(12,int(abs(angle)*r/.9))
    for t in np.linspace(0,1,count,endpoint=False):raw.append(c+r*np.array([math.cos(a0+t*angle),math.sin(a0+t*angle)]))
    apices.append(c+r*np.array([math.cos(a0+angle*.5),math.sin(a0+angle*.5)]))
raw=np.array(raw);raw=np.vstack([raw,raw[0]])
dist=np.concatenate(([0],np.cumsum(np.linalg.norm(np.diff(raw,axis=0),axis=1))));L=float(dist[-1]);N=1200
ss=np.arange(N)*L/N;xy=np.column_stack([np.interp(ss,dist,raw[:,0]),np.interp(ss,dist,raw[:,1])]);tt=ss/L
turn_indices=[int(np.argmin(np.linalg.norm(xy-a,axis=1))) for a in apices]
def pd(t,c):return (t-c+.5)%1-.5
def gauss(t,c,w):return np.exp(-.5*(pd(t,c)/w)**2)
# Broad climb with sharper, continuous crest; rolling coast is a real height displacement.
climb_t=float(tt[turn_indices[1]])-.010
crest_t=climb_t+.035
bridge_t=(float(tt[turn_indices[3]])+float(tt[turn_indices[4]]))/2
bump_t=(float(tt[turn_indices[5]])+float(tt[turn_indices[6]]))/2
valley_t=(float(tt[turn_indices[7]])+float(tt[turn_indices[8]]))/2
z=6+19*gauss(tt,climb_t,.052)+2.4*gauss(tt,crest_t,.0075)+9.5*gauss(tt,bridge_t,.050)-4.5*gauss(tt,valley_t,.033)
bump_window=np.exp(-(pd(tt,bump_t)/.036)**4)
z+=.46*np.sin((ss-bump_t*L)*math.tau/11.2)*bump_window
bank=np.zeros(N)
for i,idx in enumerate(turn_indices):bank-=fillets[i][5]*(.23 if i==2 else .065)*gauss(tt,float(tt[idx]),.013 if i==2 else .019)
tangent=np.roll(xy,-1,axis=0)-np.roll(xy,1,axis=0);tangent/=np.linalg.norm(tangent,axis=1,keepdims=True)
left=np.column_stack([-tangent[:,1],tangent[:,0]])
H=6.6
bridge_mask=(tt>float(tt[turn_indices[3]])+.021)&(tt<float(tt[turn_indices[4]])-.008)
def pt(i,o=0,dz=0):
    i=int(i)%N;p=xy[i]+left[i]*o
    return (float(p[0]),float(p[1]),float(z[i]+o*math.tan(bank[i])+.035*(1-min(abs(o)/H,1)**2)+dz))
# Continuous multi-strip road, with proper metre-scaled repeating UVs.
verts=[pt(i,o) for i in range(N) for o in [-H,-H*.5,0,H*.5,H]];faces=[];uv=[]
for i in range(N):
    j=(i+1)%N
    for k in range(4):
        faces.append((i*5+k,j*5+k,j*5+k+1,i*5+k+1))
        u0=k*H/2/14;u1=(k+1)*H/2/14;v0=ss[i]/14;v1=(ss[i]+L/N)/14
        uv.append([(u0,v0),(u0,v1),(u1,v1),(u1,v0)])
road=mesh('ROAD_SURFACE__3D_ASPHALT__COLLIDABLE',verts,faces,C,asphalt,root,True,uv)
road['collision']='Use this actual banked surface, not a flat plane'
road['asphalt_uv_tile_m']=14
# A slab has topological thickness; bridge and ordinary foundation share the same seam.
for side in [-1,1]:
    verts=[];faces=[]
    for i in range(N):verts.extend([pt(i,side*(H+.05),-.10),pt(i,side*(H+.05),-.62)])
    for i in range(N):j=(i+1)%N;faces.append((2*i,2*j,2*j+1,2*i+1))
    mesh('Road deck fascia',verts,faces,C,concrete,root)

def ribbon(name,o0,o1,dz,material,mask=None):
    v=[];f=[]
    for i in range(N):
        if mask is not None and not mask[i]:continue
        j=(i+1)%N;k=len(v);v.extend([pt(i,o0,dz),pt(j,o0,dz),pt(j,o1,dz),pt(i,o1,dz)]);f.append((k,k+1,k+2,k+3))
    return mesh(name,v,f,C,material,root)
for side in [-1,1]:ribbon('Continuous edge line',side*(H-.46),side*(H-.31),.0015,white)
ribbon('Broken lane guide',-.065,.065,.0015,white,(ss%13)<5)
# Kerbs only near corner arcs. Alternating triangles have genuine raised geometry.
corner_mask=np.zeros(N,dtype=bool)
for i,idx in enumerate(turn_indices):
    arc_len=abs(fillets[i][4])*fillets[i][3]
    corner_mask |= abs(pd(tt,float(tt[idx])))*L<(arc_len/2+7)
for side in [-1,1]:
    curb=ribbon('Raised alternating kerb',side*(H+.03),side*(H+1.12),.11,white,corner_mask)
    curb.data.materials.append(orange)
    for poly in curb.data.polygons:
        x=Vector(poly.center) # centers evaluated after update below are not needed for assignment.
    # Assign by actual strip distance, not object order guesses.
    for poly,i in zip(curb.data.polygons,np.flatnonzero(corner_mask)):poly.material_index=int(ss[i]/2.7)%2
# Guardrails: folded W profile is swept along the full circuit; no block placeholders.
for side in [-1,1]:
    v=[];f=[];profile=[(0,.73),(.08,.80),(.015,.93),(.08,1.06),(0,1.14)]
    for i in range(N):
        for off,h in profile:v.append(pt(i,side*(H+2.0+off),h))
    for i in range(N):
        j=(i+1)%N
        for k in range(4):f.append((i*5+k,j*5+k,j*5+k+1,i*5+k+1))
    mesh('Folded galvanised W-beam',v,f,C,steel,root,True)
    # Linked post meshes reduce final GLB memory and preserve detail.
    template=box('Guardrail post template',(0,0,0),(.11,.12,1.2),steel,C,root,.008)
    for k,s in enumerate(np.arange(0,L,6.5)):
        i=int(s/L*N)%N
        if k==0:o=template
        else:o=bpy.data.objects.new('Guardrail post',template.data);C.objects.link(o);o.parent=root
        o.location=pt(i,side*(H+2.05),.55);o.rotation_euler[2]=math.atan2(tangent[i,1],tangent[i,0])
        if k%4==0:
            box('Amber barrier reflector',pt(i,side*(H+1.93),1.04),(.08,.12,.10),amber,C,root,.012)
# Bridge: underside cross-beams, marine piers, footings and rail tie members.
bi=np.flatnonzero(bridge_mask)
if len(bi):
    for k,i in enumerate(bi[::max(1,int(18/(L/N)))]):
        a=Vector(pt(i,-H-1,-.68));b=Vector(pt(i,H+1,-.68))
        beam=rod('Bridge transverse steel box girder',a,b,.32,steel,C,root,4)
        for side in [-1,1]:
            x,y,deck=pt(i,side*(H-1.0),-.90)
            cylinder('Saltwater bridge pier',(x,y,(deck-4)/2),.64,deck+4,concrete,C,root,vertices=20)
            box('Bridge pier wave footing',(x,y,-3.8),(2.7,2.7,.7),concrete,C,root,.17)
    for side in [-1,1]:
        tube('Bridge tension beam',[pt(i,side*(H-.65),-1.1) for i in bi[::5]],.22,steel,C,root,8)
# Start/finish checker and grid markings, positioned on the long southern straight.
start_s=53.0;start_i=int(start_s/L*N)
for a in range(16):
    for b in range(4):
        si=int((start_s+b*.7)/L*N)%N;sj=int((start_s+(b+1)*.7)/L*N)%N
        o0=-H+2*H*a/16;o1=-H+2*H*(a+1)/16
        mesh('Start finish checker', [pt(si,o0,.0018),pt(sj,o0,.0018),pt(sj,o1,.0018),pt(si,o1,.0018)],[(0,1,2,3)],C,white if (a+b)%2==0 else black,root)
for row in range(4):
    for lane in [-1,1]:
        ii=int((start_s-11-row*8)/L*N)%N;offset=lane*3.2
        for a,b in [(offset-1.1,offset+1.1)]:
            mesh('Grid transverse paint',[pt(ii,a,.0018),pt((ii+1)%N,a,.0018),pt((ii+1)%N,b,.0018),pt(ii,b,.0018)],[(0,1,2,3)],C,white,root)
        for off in [offset-1.1,offset+1.1]:
            jj=int((ss[ii]+2.8)/L*N)%N
            mesh('Grid box edge',[pt(ii,off-.05,.0018),pt(jj,off-.05,.0018),pt(jj,off+.05,.0018),pt(ii,off+.05,.0018)],[(0,1,2,3)],C,white,root)
# Overhead gantry with legible native mesh lettering facing approaching racers.
def road_rotation(i):
    d=Vector((float(tangent[i,0]),float(tangent[i,1]),0));r=Vector((float(-left[i,0]),float(-left[i,1]),0));up=Vector((0,0,1));n=-d
    return Matrix((r,up,n)).transposed().to_euler()
i=start_i
for side in [-1,1]:
    a=pt(i,side*9.6,0);b=pt(i,side*9.6,6.5)
    rod('Start gantry tubular leg',a,b,.19,black,C,root,16)
    box('Gantry foot anchorage',pt(i,side*9.6,.13),(1.3,1.3,.3),concrete,C,root,.08)
rod('Start gantry upper span',pt(i,-9.6,6.5),pt(i,9.6,6.5),.20,black,C,root,16)
rod('Start gantry lower span',pt(i,-9.6,5.1),pt(i,9.6,5.1),.16,black,C,root,16)
for off in np.arange(-9,9,1.5):rod('Gantry triangulation',pt(i,float(off),5.1),pt(i,float(off+1.5),6.5),.055,steel,C,root)
loc=Vector(pt(i,0,5.85))-Vector((tangent[i,0],tangent[i,1],0))*.24
panel=box('Start branded fascia',tuple(loc),(17.7,.19,1.18),black,C,root,.08)
panel.rotation_euler[2]=math.atan2(tangent[i,1],tangent[i,0])-math.pi/2
text3d('SUNSET APEX GP gantry lettering','SUNSET APEX GP',tuple(loc-Vector((tangent[i,0],tangent[i,1],0))*.14+Vector((0,0,.13))),.72,light,C,root,road_rotation(i),.008)
text3d('Circuit gantry lettering','SUNSET COAST CIRCUIT',tuple(loc-Vector((tangent[i,0],tangent[i,1],0))*.14+Vector((0,0,-.34))),.22,amber,C,root,road_rotation(i),.003)
# Twelve turn boards and metadata anchor empties, plus the physical feature boards.
for k,idx in enumerate(turn_indices):
    anchor=empty('TURN_%02d__%s'%(k+1,names[k].upper().replace(' ','_')),C,pt(idx),root);anchor['turn']=k+1;anchor['name']=names[k]
    ii=(idx-int(22/L*N))%N;side=-fillets[k][5];offset=side*(H+3.2)
    rod('Corner board pole',pt(ii,offset,.0),pt(ii,offset,2.5),.06,steel,C,root)
    pos=pt(ii,offset,2.17);rot=road_rotation(ii)
    b=box('Turn board',pos,(1.3,.11,1.15),teal,C,root,.05);b.rotation_euler[2]=math.atan2(tangent[ii,1],tangent[ii,0])-math.pi/2
    p=Vector(pos)-Vector((tangent[ii,0],tangent[ii,1],0))*.08
    text3d('Corner number','%02d'%(k+1),tuple(p),.60,light,C,root,rot,.004)
features=[('SUNSET CLIMB',climb_t-.04),('BLIND CREST',crest_t-.015),('OCEAN BRIDGE',bridge_t-.035),('BUMPY COAST',bump_t-.035),('DIP VALLEY',valley_t-.025),('FINAL CHICANE',float(tt[turn_indices[9]])-.02)]
for label,t in features:
    idx=int(t*N)%N;offset=-H-4.1
    rod('Feature sign pole',pt(idx,offset,0),pt(idx,offset,3.5),.07,black,C,root)
    pos=Vector(pt(idx,offset,3.0));b=box(label+' sign backing',pos,(5.4,.15,.85),black,C,root,.06);b.rotation_euler[2]=math.atan2(tangent[idx,1],tangent[idx,0])-math.pi/2
    text3d(label+' lettering',label,tuple(pos-Vector((tangent[idx,0],tangent[idx,1],0))*.10),.40,light,C,root,road_rotation(idx),.004)
# AI/checkpoint integration data is declarative asset metadata, not game code.
checkpoint_count=48
meta={'name':'SUNSET COAST CIRCUIT','units':'meters','coordinate_system':'Blender Z-up, +Y world axis; GLB converts Y up','length_m':round(L,3),'road_width_m':2*H,'turn_count':12,'start_finish_s_m':start_s,'sample_spacing_m':L/N,'height_min_m':float(z.min()),'height_max_m':float(z.max()),'max_bank_deg':float(np.max(abs(bank))*180/math.pi),'features':[{'name':label,'s_m':float((t%1)*L)} for label,t in features], 'turns':[{'number':k+1,'name':names[k],'sample':idx,'s_m':float(ss[idx]),'radius_m':float(fillets[k][3]),'turn_angle_deg':float(fillets[k][4]*180/math.pi)} for k,idx in enumerate(turn_indices)],'samples':[{'i':i,'s':float(ss[i]),'position':list(pt(i)),'tangent':[float(tangent[i,0]),float(tangent[i,1]),float((z[(i+1)%N]-z[i-1])/(2*L/N))],'bank_rad':float(bank[i]),'half_width':H,'bridge':bool(bridge_mask[i])} for i in range(N)],'checkpoints':[{'id':k,'sample':int((start_i+k*N/checkpoint_count)%N),'s_m':float((start_s+k*L/checkpoint_count)%L),'half_width_m':H+1.2} for k in range(checkpoint_count)],'sector_start_checkpoints':[0,16,32],'implementation_status':'Only geometry and metadata. AI, lap/sector logic, wrong way and anti-cut are NOT IMPLEMENTED in this asset-only session.'}
(ROOT/'track-centerline.json').write_text(json.dumps(meta,indent=2))
add_full_width_bridge_deck(meta['samples'],C,root)
root['length_m']=L;root['height_min_m']=float(z.min());root['height_max_m']=float(z.max())
# A light, separate collision surface export, with original road camber retained.
CC=collection('COLLISION_REFERENCE__NOT_IN_VISUAL_GLB')
cv=[];cf=[]
for i in range(0,N,4):cv.extend([pt(i,-H),pt(i,0),pt(i,H)])
cn=N//4
for i in range(cn):
    j=(i+1)%cn
    for k in range(2):cf.append((i*3+k,j*3+k,j*3+k+1,i*3+k+1))
collision=mesh('TRACK_COLLISION__BANKED_3D',cv,cf,CC,None);collision.hide_render=True
bpy.ops.object.select_all(action='DESELECT');collision.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(ROOT/'track-collision.glb'),export_format='GLB',use_selection=True,export_materials='NONE',export_yup=True,export_extras=True)
collision.hide_set(True)
# Preview stage; world.blend supplies the final matching island and ocean.
PRE=collection('TRACK_PREVIEW_STAGE__NOT_EXPORTED')
blue=mat('Preview sea',(.025,.10,.145),.15,.43)
box('Preview sea stage',(0,0,-3),(1600,1600,.3),blue,PRE,radius=0)
sun();area('Sky fill',(-120,80,170),(0,0,0),180000,(.50,.57,1),250)
camera('Circuit top view',(-5,-12,700),(-5,-4,0),ortho=520)
for paint_obj in C.all_objects:
    if paint_obj.name.startswith(('Continuous edge line','Broken lane guide','Start finish checker','Grid transverse paint','Grid box edge')):paint_obj['paint_thickness_corrected']=True
save_export('track',C)
if '--no-render' not in sys.argv:
    render('track-top.png',1280,1100,16)
    cidx=int(crest_t*N);p=Vector(pt(cidx));d=Vector((tangent[cidx,0],tangent[cidx,1],0))
    camera('Blind crest actual geometry',tuple(p-d*50+Vector((0,0,18))),tuple(p+d*30),42)
    render('track-blind-crest.png',1280,800,16)
print('TRACK_BUILD_COMPLETE length_m',L,'height_range',float(z.min()),float(z.max()),flush=True)
