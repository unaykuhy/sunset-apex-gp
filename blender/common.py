"""Original offline Blender asset tooling for SUNSET APEX GP. No game runtime code."""
import bpy, math, random, json, os, time
from pathlib import Path
from mathutils import Vector
import numpy as np
ROOT=Path(__file__).resolve().parent
random.seed(707)

def reset(name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.name=name
    bpy.context.scene.unit_settings.system='METRIC'
    bpy.context.scene.unit_settings.scale_length=1.0
    bpy.context.scene.render.engine='CYCLES'
    bpy.context.scene.cycles.device='CPU'
    bpy.context.scene.cycles.samples=24
    bpy.context.scene.cycles.use_denoising=True
    bpy.context.scene.render.threads_mode='FIXED'
    bpy.context.scene.render.threads=3
    bpy.context.scene.render.resolution_x=1280
    bpy.context.scene.render.resolution_y=800
    bpy.context.scene.render.resolution_percentage=100
    bpy.context.scene.render.image_settings.file_format='PNG'
    bpy.context.scene.view_settings.view_transform='AgX'
    bpy.context.scene.render.film_transparent=False
    world=bpy.data.worlds.new('Sunset atmosphere')
    world.use_nodes=True
    world.node_tree.nodes['Background'].inputs['Color'].default_value=(.18,.12,.26,1)
    world.node_tree.nodes['Background'].inputs['Strength'].default_value=.5
    bpy.context.scene.world=world
    c=bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c

def collection(name):
    c=bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c); return c

def link(obj,col,parent=None):
    for c in list(obj.users_collection): c.objects.unlink(obj)
    col.objects.link(obj)
    if parent is not None: obj.parent=parent
    return obj

def empty(name,col,loc=(0,0,0),parent=None):
    o=bpy.data.objects.new(name,None);col.objects.link(o);o.location=loc
    if parent is not None:o.parent=parent
    return o

def mat(name,color,metal=0,rough=.5,emission=0):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color[:3],color[3] if len(color)>3 else 1)
    m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=m.diffuse_color
    p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough
    if emission:
        p.inputs['Emission Color'].default_value=m.diffuse_color;p.inputs['Emission Strength'].default_value=emission
    return m

def mesh(name,verts,faces,col,material=None,parent=None,smooth=False,uv=None):
    me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update()
    o=bpy.data.objects.new(name,me);col.objects.link(o)
    if material:me.materials.append(material)
    if parent:o.parent=parent
    if smooth:
        for p in me.polygons:p.use_smooth=True
    if uv:
        layer=me.uv_layers.new(name='UVMap')
        for poly,coords in zip(me.polygons,uv):
            for li,co in zip(poly.loop_indices,coords):layer.data[li].uv=co
    return o

def bevel(o,width=.04,segments=3):
    mod=o.modifiers.new('Manufactured edge radii','BEVEL');mod.width=width;mod.segments=segments
    mod.affect='EDGES'
    mod=o.modifiers.new('Weighted surface normals','WEIGHTED_NORMAL');mod.keep_sharp=True
    return o

def box(name,loc,scale,material,col,parent=None,radius=.03,rotation=None):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc)
    o=bpy.context.object;o.name=name;o.dimensions=scale
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if material:o.data.materials.append(material)
    if rotation:o.rotation_euler=rotation
    link(o,col,parent)
    if radius:bevel(o,radius,3)
    return o

def uv_sphere(name,loc,scale,material,col,parent=None,seg=24,rings=12):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg,ring_count=rings,radius=1,location=loc)
    o=bpy.context.object;o.name=name;o.scale=scale
    if material:o.data.materials.append(material)
    link(o,col,parent)
    for p in o.data.polygons:p.use_smooth=True
    return o

def tube(name,points,radius,material,col,parent=None,sides=10,closed=False):
    pts=[Vector(p) for p in points];verts=[];n=len(pts)
    for i,p in enumerate(pts):
        tangent=(pts[(i+1)%n]-pts[i-1]) if (closed or 0<i<n-1) else (pts[1]-pts[0] if i==0 else pts[-1]-pts[-2])
        tangent.normalize();ref=Vector((0,0,1))
        if abs(tangent.dot(ref))>.95:ref=Vector((0,1,0))
        a=tangent.cross(ref).normalized();b=tangent.cross(a).normalized()
        for k in range(sides):
            v=p+radius*(math.cos(k*math.tau/sides)*a+math.sin(k*math.tau/sides)*b);verts.append(tuple(v))
    faces=[]
    for i in range(n if closed else n-1):
        j=(i+1)%n
        for k in range(sides):faces.append((i*sides+k,i*sides+(k+1)%sides,j*sides+(k+1)%sides,j*sides+k))
    if not closed:faces.extend([tuple(reversed(range(sides))),tuple((n-1)*sides+k for k in range(sides))])
    return mesh(name,verts,faces,col,material,parent,True)

def rod(name,a,b,r,material,col,parent=None,sides=12):return tube(name,[a,b],r,material,col,parent,sides)

def cylinder(name,loc,r,depth,material,col,parent=None,axis='Z',vertices=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=r,depth=depth,location=loc)
    o=bpy.context.object;o.name=name
    if axis=='X':o.rotation_euler[1]=math.pi/2
    elif axis=='Y':o.rotation_euler[0]=math.pi/2
    bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
    if material:o.data.materials.append(material)
    link(o,col,parent)
    for p in o.data.polygons:p.use_smooth=len(p.vertices)==4
    return o

def ring(name,loc,major,minor,material,col,parent=None,axis='Z',n=48,m=10):
    verts=[];faces=[]
    for i in range(n):
        t=math.tau*i/n
        for j in range(m):
            p=math.tau*j/m;v=Vector(((major+minor*math.cos(p))*math.cos(t),(major+minor*math.cos(p))*math.sin(t),minor*math.sin(p)))
            if axis=='X':v=Vector((v.z,v.x,v.y))
            elif axis=='Y':v=Vector((v.x,v.z,v.y))
            verts.append(tuple(v+Vector(loc)))
    for i in range(n):
        for j in range(m):faces.append((i*m+j,i*m+(j+1)%m,((i+1)%n)*m+(j+1)%m,((i+1)%n)*m+j))
    return mesh(name,verts,faces,col,material,parent,True)

def text3d(name,body,loc,size,material,col,parent=None,rotation=(0,0,0),extrude=.001,align='CENTER'):
    cu=bpy.data.curves.new(name,'FONT');cu.body=body;cu.size=size;cu.align_x=align;cu.align_y='CENTER';cu.extrude=extrude;cu.bevel_depth=.0005
    o=bpy.data.objects.new(name,cu);col.objects.link(o);o.location=loc;o.rotation_euler=rotation
    if material:cu.materials.append(material)
    if parent:o.parent=parent
    bpy.context.view_layer.objects.active=o;o.select_set(True)
    bpy.ops.object.convert(target='MESH');o.select_set(False)
    return o

def camera(name,loc,target,lens=45,ortho=None):
    c=bpy.data.cameras.new(name);o=bpy.data.objects.new(name,c);bpy.context.scene.collection.objects.link(o)
    o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
    c.lens=lens;c.clip_end=4000
    if ortho:c.type='ORTHO';c.ortho_scale=ortho
    bpy.context.scene.camera=o;return o

def area(name,loc,target,power,color,size):
    l=bpy.data.lights.new(name,'AREA');l.energy=power;l.color=color;l.shape='DISK';l.size=size
    o=bpy.data.objects.new(name,l);bpy.context.scene.collection.objects.link(o);o.location=loc
    o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();return o

def sun():
    l=bpy.data.lights.new('Late golden sun','SUN');l.energy=2.5;l.color=(1,.47,.22);l.angle=.10
    o=bpy.data.objects.new('Late golden sun',l);bpy.context.scene.collection.objects.link(o);o.rotation_euler=(.78,-.4,-1.1)
    return o

def save_export(stem,col,extras=None):
    bpy.ops.object.select_all(action='DESELECT')
    for o in col.all_objects:
        if o.type in {'MESH','EMPTY','ARMATURE'}:o.select_set(True)
    if extras:
        for k,v in extras.items():bpy.context.scene[k]=v
    # Export only the asset collection; studio lights/cameras/backdrop are excluded.
    bpy.ops.export_scene.gltf(filepath=str(ROOT/(stem+'.glb')),export_format='GLB',use_selection=True,export_extras=True,export_yup=True,export_apply=True,export_materials='EXPORT',export_cameras=False,export_lights=False,export_texcoords=True,export_normals=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/(stem+'.blend')),compress=True)
    write_stats(stem,col)

def write_stats(stem,col):
    dg=bpy.context.evaluated_depsgraph_get();vs=fs=ts=0;unique=set();by=[]
    for o in col.all_objects:
        if o.type!='MESH':continue
        ev=o.evaluated_get(dg);me=ev.to_mesh();me.calc_loop_triangles()
        v,f,t=len(me.vertices),len(me.polygons),len(me.loop_triangles)
        vs+=v;fs+=f;ts+=t
        by.append({'name':o.name,'vertices':v,'polygons':f,'triangles':t});unique.add(o.data.name)
        ev.to_mesh_clear()
    d={'model':stem,'vertices_evaluated_instances':vs,'polygons_evaluated_instances':fs,'triangles_evaluated_instances':ts,'mesh_objects':len(by),'unique_source_meshes':len(unique),'objects':by}
    (ROOT/(stem+'-stats.json')).write_text(json.dumps(d,indent=2))
    print('ASSET_STATS',stem,vs,fs,ts,flush=True)
    return d

def render(name,x=1280,y=800,samples=24):
    s=bpy.context.scene;s.render.resolution_x=x;s.render.resolution_y=y;s.cycles.samples=samples
    s.render.filepath=str(ROOT/'previews'/name)
    t=time.time();bpy.ops.render.render(write_still=True)
    print('RENDER_SAVED',name,round(time.time()-t,2),flush=True)

def image_materials():
    """Original baked 14-metre asphalt tile: irregular repairs, branches, aggregate."""
    rng=np.random.default_rng(707);n=1024;yy,xx=np.mgrid[:n,:n]
    gray=np.clip(.185+rng.normal(0,.021,(n,n))+.006*np.sin(xx*.031)*np.sin(yy*.027),.08,.31)
    rough=np.clip(.88+rng.normal(0,.025,(n,n)),.73,.97)
    # Two irregular feathered repairs, rather than a dense repeated rectangular quilt.
    for cx,cy,rx,ry in [(270,350,95,150),(760,840,130,62)]:
        a=np.arctan2((yy-cy)/ry,(xx-cx)/rx)
        edge=np.sqrt(((xx-cx)/rx)**2+((yy-cy)/ry)**2)-(1+.10*np.sin(a*7)+.055*np.sin(a*13))
        mask=np.clip(-edge*30,0,1);gray*=1-mask*.19;rough-=mask*.09
    def line(x,y,nx,ny,value,width=1):
        count=int(max(abs(nx-x),abs(ny-y)))+2
        ix=np.linspace(x,nx,count).astype(int);iy=np.linspace(y,ny,count).astype(int)
        good=(ix>=0)&(ix<n)&(iy>=0)&(iy<n);ix=ix[good];iy=iy[good]
        for offset in range(-width,width+1):gray[iy,np.clip(ix+offset,0,n-1)]=value+rng.uniform(0,.006)
    for k in range(13):
        x,y=rng.uniform(80,n-80,2);heading=rng.uniform(0,math.tau)
        for j in range(int(rng.integers(3,8))):
            heading+=rng.uniform(-.8,.8);length=rng.uniform(13,58);nx=x+math.cos(heading)*length;ny=y+math.sin(heading)*length
            line(x,y,nx,ny,.085,1);line(x,y,nx,ny,.034,0)
            if j%3==1:line(nx,ny,nx+math.cos(heading+1)*30,ny+math.sin(heading+1)*30,.045,0)
            x,y=nx,ny
    rgb=np.stack((gray*.94,gray*.98,gray*1.035,np.ones_like(gray)),axis=-1).astype('float32')
    image=bpy.data.images.new('Original cracked asphalt • 1K',width=n,height=n,alpha=False)
    image.pixels.foreach_set(rgb.ravel());image.filepath_raw=str(ROOT/'textures'/'asphalt-basecolor.png');image.file_format='PNG';image.save();image.pack()
    dy,dx=np.gradient(gray);normal=np.stack((-dx*3,-dy*3,np.ones_like(dx)),axis=-1);normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
    rgba=np.concatenate((normal*.5+.5,np.ones((n,n,1))),axis=-1).astype('float32')
    ni=bpy.data.images.new('Asphalt aggregate tangent normal • 1K',width=n,height=n,alpha=False);ni.colorspace_settings.name='Non-Color';ni.pixels.foreach_set(rgba.ravel());ni.filepath_raw=str(ROOT/'textures'/'asphalt-normal.png');ni.file_format='PNG';ni.save();ni.pack()
    rgba[:,:,0]=1;rgba[:,:,1]=rough;rgba[:,:,2]=0;rgba[:,:,3]=1
    ri=bpy.data.images.new('Asphalt packed occlusion roughness metallic • 1K',width=n,height=n,alpha=False);ri.colorspace_settings.name='Non-Color';ri.pixels.foreach_set(rgba.ravel());ri.filepath_raw=str(ROOT/'textures'/'asphalt-orm.png');ri.file_format='PNG';ri.save();ri.pack()
    m=mat('ASPHALT | cracked, patched aggregate',(.15,.16,.18),0,.9);nd=m.node_tree.nodes;lk=m.node_tree.links;p=nd['Principled BSDF']
    tx=nd.new('ShaderNodeTexImage');tx.image=image;tx.extension='REPEAT';lk.new(tx.outputs['Color'],p.inputs['Base Color'])
    nt=nd.new('ShaderNodeTexImage');nt.image=ni;nt.extension='REPEAT';nm=nd.new('ShaderNodeNormalMap');nm.inputs['Strength'].default_value=.48;lk.new(nt.outputs['Color'],nm.inputs['Color']);lk.new(nm.outputs['Normal'],p.inputs['Normal'])
    rt=nd.new('ShaderNodeTexImage');rt.image=ri;sp=nd.new('ShaderNodeSeparateColor');lk.new(rt.outputs['Color'],sp.inputs['Color']);lk.new(sp.outputs['Green'],p.inputs['Roughness']);lk.new(sp.outputs['Blue'],p.inputs['Metallic'])
    return m

def add_full_width_bridge_deck(samples,col,root):
    """Reinforced full-width slab supports both parapets and lamp footings."""
    name='BRIDGE_FULL_WIDTH_REINFORCED_DECK'
    existing=bpy.data.objects.get(name)
    if existing:return existing
    ids=[i for i,s in enumerate(samples) if s['bridge']]
    if len(ids)<2:raise RuntimeError('No bridge span in centerline metadata')
    material=bpy.data.materials.get('Bridge deck / salt weathered concrete') or mat('Bridge deck / salt weathered concrete',(.39,.38,.35),0,.9)
    v=[];f=[]
    for i in ids:
        s=samples[i];p=Vector(s['position']);d=s['tangent'];left=Vector((-d[1],d[0],0));p.z-=.035
        for off,h in [(-9.25,-.15),(9.25,-.15),(9.25,-.80),(-9.25,-.80)]:
            q=p+left*off;q.z+=off*math.tan(s['bank_rad'])+h;v.append(tuple(q))
    for k in range(len(ids)-1):
        for j in range(4):f.append((k*4+j,(k+1)*4+j,(k+1)*4+(j+1)%4,k*4+(j+1)%4))
    f.extend([(3,2,1,0),tuple((len(ids)-1)*4+j for j in range(4))])
    o=mesh(name,v,f,col,material,root)
    o['width_m']=18.5;o['slab_depth_m']=.65;o['purpose']='Actual concrete shoulders supporting bridge parapets and light poles'
    for post in list(col.all_objects):
        if not post.name.startswith('Guardrail post') or post.get('bridge_foundation_extended'):continue
        p=post.location;idx=min(ids,key=lambda i:(samples[i]['position'][0]-p.x)**2+(samples[i]['position'][1]-p.y)**2)
        if (samples[idx]['position'][0]-p.x)**2+(samples[idx]['position'][1]-p.y)**2<11**2:
            post.scale.z*=1.125;post.location.z-=.075;post['bridge_foundation_extended']=True
    root['bridge_full_width_deck_m']=18.5
    return o
