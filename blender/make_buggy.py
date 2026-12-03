"""SUNSET APEX GP / detailed open-wheel desert buggy. Run with Blender 4.5."""
import sys, math, json, time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *

C=reset('BUGGY_07_ASSET')
root=empty('APEX_07__SPEED__ROOT',C)
root['asset']='SUNSET APEX GP / original off-road buggy'
root['variant']='Speed';root['forward_blender']='+Y';root['units']='meters'
root['wheelbase_m']=2.8;root['wheel_radius_m']=.62
root['top_speed_kmh']=208;root['acceleration_multiplier']=1.1;root['grip_multiplier']=.94;root['drift_multiplier']=1.0
paint=mat('07 | sunset orange metallic',(.94,.205,.025),.64,.27)
p=paint.node_tree.nodes['Principled BSDF'];p.inputs['Coat Weight'].default_value=.42;p.inputs['Coat Roughness'].default_value=.19
accent=mat('Accent | warm ivory',(.92,.91,.79),.18,.35)
carbon=mat('Dry carbon composite',(.024,.031,.038),.18,.49)
rubber=mat('TERRA all-terrain vulcanised rubber',(.025,.029,.031),0,.87)
treadmat=mat('Tire tread cut surface',(.034,.039,.040),0,.92)
steel=mat('Cage | satin graphite titanium',(.075,.092,.105),.78,.29)
alum=mat('Machined aluminium',(.52,.57,.61),.91,.23)
black=mat('Black powder coating',(.014,.019,.025),.45,.46)
seatmat=mat('Woven charcoal bucket seat',(.038,.045,.053),0,.91)
red=mat('Anodised shock body / harness',(.68,.037,.014),.54,.33)
chrome=mat('Polished damper rod',(.6,.68,.73),1,.14)
light=mat('Warm white LED phosphor',(1,.86,.57),.1,.25,7)
taillight=mat('Brake LED',(.85,.008,.004),.1,.25,4)
blueled=mat('Instrument cyan',(.01,.65,.88),.15,.2,3)

# Lower welded chassis, skid plate and real mechanical clearances.
box('Belly skid plate',(0,0,.46),(1.38,3.2,.07),alum,C,root,.035)
box('Underbody composite tub',(0,-.05,.61),(1.30,2.65,.24),carbon,C,root,.10)
for s in [-1,1]:
    tube('Chassis lower rail',[(s*.67,-1.62,.54),(s*.75,-.65,.52),(s*.72,.65,.55),(s*.48,1.7,.65)],.045,steel,C,root,12)
    tube('Upper side-impact rail',[(s*.71,-1.34,1.03),(s*.82,-.65,1.08),(s*.78,.66,1.05),(s*.47,1.65,.84)],.038,steel,C,root,12)
    for y in [-1.3,-.55,.4,1.22]:rod('Chassis diagonal',(s*.67,y,.53),(s*.77,y+.35,1.04),.028,steel,C,root)
for y in [-1.40,-.65,.4,1.4]:rod('Tub cross-member',(-.65,y,.56),(.65,y,.56),.035,steel,C,root)

# Smooth crowned body sections, a separate nose shell and shaped sidepods.
def loft(name,sections,material):
    # Cross-section perimeter: deck crown, shoulders, side wall and bottom return.
    verts=[]
    for y,w,z in sections:
        for x,dz in [(-w*.94,-.2),(-w,0),(-w*.78,.10),(0,.16),(w*.78,.10),(w,0),(w*.94,-.2),(0,-.28)]:verts.append((x,y,z+dz))
    faces=[]
    for i in range(len(sections)-1):
        for k in range(8):faces.append((i*8+k,i*8+(k+1)%8,(i+1)*8+(k+1)%8,(i+1)*8+k))
    faces += [tuple(reversed(range(8))),tuple((len(sections)-1)*8+k for k in range(8))]
    o=mesh(name,verts,faces,C,material,root,True);bevel(o,.045,3);return o
loft('Sculpted aerodynamic nose',[(.55,.65,.97),(.83,.68,.98),(1.15,.61,.93),(1.57,.48,.83),(1.83,.34,.76)],paint)
loft('Engine rear body shoulder',[(-1.66,.50,.94),(-1.42,.71,1.03),(-1.04,.75,1.01),(-.84,.71,1.0)],paint)
for s in [-1,1]:
    pts=[(s*.70,-1.0,.88),(s*.80,-.65,1.02),(s*.79,.45,1.03),(s*.66,.72,.97),(s*.57,.60,.67),(s*.62,-.90,.63)]
    faces=[(0,1,2,3,4,5)] if s>0 else [(5,4,3,2,1,0)]
    o=mesh('Formed side protection panel',pts,faces,C,paint,root)
    solid=o.modifiers.new('Aluminium panel thickness','SOLIDIFY');solid.thickness=.022;bevel(o,.018,3)
    rod('Ivory side accent',(s*.812,-.68,.98),(s*.803,.41,.99),.018,accent,C,root)
    box('Carbon rock slider',(s*.80,-.15,.58),(.12,1.95,.10),carbon,C,root,.035)
    # Outside-facing race numbers and small sponsor lettering, all actual mesh.
    rot=(math.pi/2,0,s*math.pi/2)
    text3d('Race number 07 — side','07',(s*.819,-.10,.85),.31,accent,C,root,rot,.001)
    text3d('APEX side lettering','APEX',(s*.824,-.62,.81),.07,black,C,root,rot,.0005)
# Hood number and seam details.
text3d('Hood race number','07',(0,1.15,1.10),.40,accent,C,root,(0,0,0),.001)
for s in [-1,1]:
    rod('Hood seam',(s*.46,.72,1.079),(s*.34,1.61,.96),.006,black,C,root,8)
    for y in [.83,1.45]:
        cylinder('Quarter-turn body fastener',(s*.47,y,1.10 if y<1 else .99),.022,.009,alum,C,root,vertices=12)
        rod('Fastener slot',(s*.47-.012,y,1.107 if y<1 else .997),(s*.47+.012,y,1.107 if y<1 else .997),.003,black,C,root,6)

# Exposed roll cage: continuous bent main hoops, roof rails, braces and gussets.
for y,z,w in [(-.76,2.01,.65),(.73,1.91,.58)]:
    tube('Main bent roll hoop',[(-.74,y,.65),(-.76,y,1.45),(-w,y,z-.12),(-w+.09,y,z),(w-.09,y,z),(w,y,z-.12),(.76,y,1.45),(.74,y,.65)],.043,steel,C,root,12)
for s in [-1,1]:
    tube('Upper longitudinal cage rail',[(s*.62,-.76,1.98),(s*.61,-.25,2.01),(s*.56,.73,1.91)],.039,steel,C,root,12)
    rod('Rear cage buttress',(s*.62,-.76,1.95),(s*.63,-1.52,.85),.035,steel,C,root)
    rod('Side opening diagonal',(s*.74,-.7,1.06),(s*.74,.64,.70),.029,steel,C,root)
    rod('Cage A pillar tie',(s*.57,.73,1.90),(s*.62,1.24,.90),.033,steel,C,root)
rod('Rear cage X brace',(-.60,-.79,1.90),(.69,-.81,.88),.025,steel,C,root)
rod('Rear cage X brace',(.60,-.79,1.90),(-.69,-.81,.88),.025,steel,C,root)
# Cambered roof leaves the open sides and occupants visible.
verts=[]
for y in [-.80,-.4,.1,.76]:
    for x in [-.64,-.32,0,.32,.64]:verts.append((x,y,2.055-.055*abs(x)/.64-.06*(y+.8)/1.56))
faces=[]
for j in range(3):
    for i in range(4):faces.append((j*5+i,j*5+i+1,(j+1)*5+i+1,(j+1)*5+i))
o=mesh('Crowned floating metal roof',verts,faces,C,paint,root,True)
s=o.modifiers.new('Roof shell','SOLIDIFY');s.thickness=.018;bevel(o,.015,2)
text3d('Roof race number','07',(0,-.07,2.072),.57,accent,C,root,extrude=.001)
text3d('Roof SUNSET APEX','SUNSET APEX',(0,-.58,2.075),.105,accent,C,root,extrude=.001)

# Contoured bucket seats, harnesses and the open cockpit.
for x in [-.36,.36]:
    box('Bucket seat lower cushion',(x,-.24,.75),(.48,.59,.18),seatmat,C,root,.09)
    o=box('Contoured tall seat back',(x,-.50,1.14),(.45,.16,.78),seatmat,C,root,.10,(-.14,0,0))
    box('Integrated head restraint',(x,-.56,1.56),(.34,.16,.25),carbon,C,root,.065)
    for ss in [-1,1]:
        uv_sphere('Seat hip bolster',(x+ss*.22,-.16,.88),(.075,.28,.16),seatmat,C,root,20,10)
        rod('Five-point shoulder harness',(x+ss*.10,-.57,1.47),(x+ss*.07,-.28,.89),.028,red,C,root,8)
        rod('Harness lap belt',(x+ss*.23,-.17,.82),(x,-.10,.87),.025,red,C,root,8)
    cylinder('Harness buckle',(x,-.06,.89),.045,.024,alum,C,root,axis='Y',vertices=16)
box('Carbon dashboard crossbeam',(0,.63,1.12),(1.17,.28,.21),carbon,C,root,.055)
box('Dashboard digital display',(-.35,.471,1.16),(.24,.024,.11),black,C,root,.014)
text3d('Digital speed display','000',(-.35,.454,1.162),.072,blueled,C,root,(math.pi/2,0,0),.0003)
rod('Steering column',(-.35,.59,1.08),(-.35,.20,1.18),.027,steel,C,root)
ring('Suede steering wheel',(-.35,.18,1.20),.185,.021,black,C,root,axis='Y',n=40,m=8)
for a in [0,2.1,4.2]:rod('Steering spoke',(-.35,.18,1.20),(-.35+.16*math.cos(a),.18,1.20+.16*math.sin(a)),.014,alum,C,root)
cylinder('Steering hub',(-.35,.18,1.20),.046,.047,black,C,root,'Y',20)
rod('Sequential shift lever',(.13,.15,.79),(.13,.25,1.02),.014,alum,C,root)
uv_sphere('Shift knob',(.13,.25,1.03),(.035,.035,.04),black,C,root)
# Mesh safety net on passenger side, open driver side.
for y in np.linspace(-.62,.53,9):rod('Passenger safety net vertical',(.755,float(y),1.10),(.67,float(y),1.69),.006,black,C,root,6)
for z in np.linspace(1.12,1.68,5):rod('Passenger safety net horizontal',(.74,-.62,float(z)),(.69,.53,float(z)),.006,black,C,root,6)

# Engine, intake, cooling pack, visible cylinders and twin stainless exhausts.
box('Transaxle differential',(0,-1.35,.71),(.48,.48,.34),alum,C,root,.08)
box('Rear engine block',(0,-1.27,1.02),(.68,.64,.40),black,C,root,.08)
for s in [-1,1]:
    box('V-bank cam cover',(s*.28,-1.27,1.24),(.27,.66,.18),alum,C,root,.04,(0,s*.26,0))
    for y in [-1.48,-1.30,-1.12]:
        cylinder('Engine cover bolt',(s*.29,y,1.35),.016,.016,steel,C,root,vertices=10)
        tube('Stainless exhaust header',[(s*.37,y,1.15),(s*.52,y-.09,1.06),(s*.55,-1.77,.86),(s*.29,-1.87,.88)],.026,alum,C,root,10)
    cylinder('Exhaust silencer',(s*.31,-1.73,1.10),.090,.46,alum,C,root,'Y',24)
    cylinder('Dark exhaust outlet',(s*.31,-1.977,1.10),.066,.045,black,C,root,'Y',24)
box('Tilted rear radiator',(0,-.94,1.49),(1.02,.12,.36),black,C,root,.022,(-.12,0,0))
for x in np.linspace(-.46,.46,22):rod('Radiator cooling fin',(float(x),-1.014,1.32),(float(x),-1.054,1.65),.006,alum,C,root,5)
ring('Radiator cooling fan surround',(0,-1.068,1.49),.145,.015,steel,C,root,'Y',32,6)
for a in np.linspace(0,math.tau,7,endpoint=False):
    rod('Cooling fan blade',(0,-1.077,1.49),(.13*math.cos(a),-1.077,1.49+.13*math.sin(a)),.019,black,C,root,6)
tube('Air intake snorkel',[(.45,-1.24,1.3),(.52,-1.19,1.60),(.46,-1.07,1.73)],.055,black,C,root,14)
uv_sphere('Intake rain cap',(.46,-1.07,1.75),(.11,.10,.045),carbon,C,root)
# Trailing bumper and front bumper with real bends, no wheel-covering fenders.
for y in [-1.95,1.94]:
    tube('Tubular impact bumper',[(-.69,y*.94,.67),(-.60,y,.69),(.60,y,.69),(.69,y*.94,.67)],.040,steel,C,root,12)
for s in [-1,1]:
    box('Front LED housing',(s*.39,1.66,.97),(.31,.13,.13),black,C,root,.035)
    for x in [-.09,-.03,.03,.09]:uv_sphere('Projector LED',(s*.39+x,1.735,.98),(.021,.015,.025),light,C,root,12,8)
    box('Rear LED brake housing',(s*.55,-1.70,1.11),(.21,.06,.08),black,C,root,.015)
    box('Rear brake strip',(s*.55,-1.735,1.11),(.17,.012,.032),taillight,C,root,.008)
# Roof-mounted lightbar and individual lenses.
box('Roof lightbar frame',(0,.73,1.99),(1.05,.11,.095),black,C,root,.025)
for x in np.linspace(-.46,.46,12):uv_sphere('Lightbar lens',(float(x),.793,1.99),(.031,.013,.029),light,C,root,12,6)
# Tow loop.
ring('Front tow ring',(.19,1.99,.68),.052,.011,red,C,root,'Y',24,6)

# Four independent wheel pivots; tread, sidewall, beadlock, drilled brake rotor.
def make_wheel(label,center,s):
    w=empty('WHEEL_'+label+'__ROTATE_LOCAL_X',C,center,root)
    w['spin_axis']='local X';w['radius_m']=.62;w['steering']=label.startswith('F')
    profile=[(-.235,.32),(-.245,.40),(-.23,.50),(-.195,.564),(-.145,.586),(.145,.586),(.195,.564),(.23,.50),(.245,.40),(.235,.32)]
    v=[];f=[];n=80;m=len(profile)
    for i in range(n):
        a=math.tau*i/n
        for x,r in profile:v.append((x,r*math.cos(a),r*math.sin(a)))
    for i in range(n):
        for j in range(m-1):f.append((i*m+j,((i+1)%n)*m+j,((i+1)%n)*m+j+1,i*m+j+1))
    mesh('TERRA radial tire carcass',v,f,C,rubber,w,True)
    v=[];f=[]
    for i in range(44):
        for row in [-1,0,1]:
            a=math.tau*(i+(row%2)*.5)/44
            # 132 raised tread lugs per tire, with staggered chevrons.
            for x,t,rr in [(-.073,-.043,.582),(.073,-.043,.582),(.073,.043,.582),(-.073,.043,.582),(-.063,-.037,.620),(.063,-.037,.620),(.063,.037,.620),(-.063,.037,.620)]:
                xx=x+row*.146;tt=t+x*.40*(1 if row>=0 else -1)
                v.append((xx,rr*math.cos(a)-tt*math.sin(a),rr*math.sin(a)+tt*math.cos(a)))
            k=len(v)-8
            f.extend([tuple(k+j for j in face) for face in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]])
    mesh('132 geometric chevron tread lugs',v,f,C,treadmat,w)
    for side in [-1,1]:
        x=side*.246
        ring('Raised tire sidewall rib',(x,0,0),.445,.005,rubber,C,w,'X',64,6)
        ring('Raised tire shoulder rib',(side*.231,0,0),.510,.006,rubber,C,w,'X',64,6)
        cylinder('Wheel inner barrel',(side*.12,0,0),.322,.16,black,C,w,'X',48)
        ring('Orange beadlock ring',(side*.248,0,0),.313,.022,paint,C,w,'X',56,8)
        ring('Machined rim lip',(side*.255,0,0),.286,.012,alum,C,w,'X',56,8)
        for a in np.linspace(0,math.tau,16,endpoint=False):
            cylinder('Beadlock hex bolt',(side*.272,.313*math.cos(a),.313*math.sin(a)),.012,.014,alum,C,w,'X',6)
    # Outer face has ten split spokes and five exposed wheel nuts.
    outer=s*.255
    for a in np.linspace(0,math.tau,10,endpoint=False):
        rod('Forged rim spoke',(outer,.075*math.cos(a),.075*math.sin(a)),(outer,.28*math.cos(a+.09),.28*math.sin(a+.09)),.022,alum,C,w,8)
    cylinder('Hub cap',(s*.28,0,0),.079,.055,black,C,w,'X',24)
    for a in np.linspace(0,math.tau,5,endpoint=False):cylinder('Wheel nut',(s*.317,.101*math.cos(a),.101*math.sin(a)),.016,.025,alum,C,w,'X',6)
    cylinder('Brake rotor',(s*.16,0,0),.243,.018,steel,C,w,'X',48)
    for a in np.linspace(0,math.tau,20,endpoint=False):
        cylinder('Drilled brake dark recess',(s*.174,.202*math.cos(a),.202*math.sin(a)),.008,.005,black,C,w,'X',8)
    box('Red brake caliper',(s*.183,-.18,.04),(.075,.10,.24),red,C,w,.025)
    rot=(math.pi/2,0,s*math.pi/2)
    text3d('Tire TERRA branding','T E R R A',(s*.25,-s*.05,.411),.062,accent,C,w,rot,.0004)
    text3d('Tire size marking','32 x 11.5 R15',(s*.25,0,-.42),.028,accent,C,w,rot,.0003)
    return w

for y,label in [(1.38,'F'),(-1.42,'R')]:
    for s,lr in [(-1,'L'),(1,'R')]:
        make_wheel(label+lr,(s*1.19,y,.64),s)
        for z in [.43,.76]:
            joint=(s*1.06,y,z+.06)
            for yy in [-.25,.25]:rod('Double wishbone suspension A-arm',(s*.55,y+yy,z+.10),joint,.025,steel,C,root)
            uv_sphere('Suspension ball joint',joint,(.048,.048,.048),alum,C,root,16,8)
        a=Vector((s*.63,y-.18,1.25));b=Vector((s*1.04,y,.49));axis=(b-a).normalized()
        rod('Coilover main damper',a,b,.035,red,C,root)
        rod('Chrome damper piston',a.lerp(b,.48),b,.017,chrome,C,root)
        u=axis.cross(Vector((0,1,0))).normalized();v=axis.cross(u).normalized()
        pts=[]
        for k in range(120):
            t=k/119;pos=a.lerp(b,.12+t*.65)+.060*(u*math.cos(t*math.tau*9)+v*math.sin(t*math.tau*9));pts.append(tuple(pos))
        tube('Nine-turn steel coil spring',pts,.012,alum,C,root,7)
        rod('CV half shaft',(s*.23,y,.64),(s*1.12,y,.64),.025,alum,C,root)
        for x in [.38,.95]:
            for t in range(5):ring('CV rubber bellows',(s*(x+t*.021),y,.64),.055,.013,rubber,C,root,'X',16,6)
        if label=='F':rod('Front steering tie rod',(s*.48,y-.23,.67),(s*1.05,y-.12,.69),.014,chrome,C,root)
# Small technical data plate and rear diffuser bars.
text3d('Rear chassis identification','SUNSET / APEX GP',(0,-1.81,.84),.072,accent,C,root,(math.pi/2,0,math.pi),.0005)
for x in [-.45,-.15,.15,.45]:box('Rear skid diffuser rib',(x,-1.52,.47),(.025,.5,.10),black,C,root,.005)

# Studio only: not part of selected asset export.
P=collection('PREVIEW_STUDIO__NOT_FOR_EXPORT')
ground=mat('Studio charcoal warm',(.055,.044,.049),.05,.42)
box('Studio platform',(0,0,-.08),(200,200,.12),ground,P,radius=0)
area('Large warm key',(4,2,7),(0,0,1),1350,(1,.71,.43),5)
area('Cool violet fill',(-4,-1,4),(0,0,1),1000,(.48,.55,1),4)
area('Rear rim',(1,-5,4),(0,-.3,1),1400,(1,.28,.08),3)
camera('Buggy detail hero',(5.25,7.0,3.8),(0,0,1.0),52)
save_export('buggy',C)
# Two genuinely exported colour/stat variants. Same mesh keeps parts interchangeable.
variants=[('buggy-balanced','Balanced',(.06,.48,.59),196,1.0,1.04,.95),('buggy-drift','Drift',(.34,.065,.66),202,1.02,.86,1.28)]
for stem,name,color,top,acc,grip,drift in variants:
    paint.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(*color,1);paint.diffuse_color=(*color,1)
    root['variant']=name;root['top_speed_kmh']=top;root['acceleration_multiplier']=acc;root['grip_multiplier']=grip;root['drift_multiplier']=drift
    bpy.ops.export_scene.gltf(filepath=str(ROOT/(stem+'.glb')),export_format='GLB',use_selection=True,export_extras=True,export_yup=True,export_apply=True,export_cameras=False,export_lights=False)
paint.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.94,.205,.025,1);paint.diffuse_color=(.94,.205,.025,1)
root['variant']='Speed';root['top_speed_kmh']=208;root['acceleration_multiplier']=1.1;root['grip_multiplier']=.94;root['drift_multiplier']=1.0
(ROOT/'buggy-variants.json').write_text(json.dumps({'statistics_status':'Proposed asset metadata; gameplay balance NOT TESTED','variants':[{'id':'speed','file':'buggy.glb','color':'Sunset orange','top_speed_kmh':208,'acceleration':1.10,'grip':.94,'drift':1.0},{'id':'balanced','file':'buggy-balanced.glb','color':'Lagoon teal','top_speed_kmh':196,'acceleration':1.0,'grip':1.04,'drift':.95},{'id':'drift','file':'buggy-drift.glb','color':'Violet','top_speed_kmh':202,'acceleration':1.02,'grip':.86,'drift':1.28}]},indent=2))
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'buggy.blend'),compress=True)
if '--no-render' not in sys.argv:
    render('buggy-closeup.png',1280,800,24)
    camera('Rear chase studio',(4.5,-7.2,3.1),(0,.45,1.03),48)
    render('buggy-rear-chase.png',1280,800,20)
print('BUGGY_BUILD_COMPLETE',flush=True)
