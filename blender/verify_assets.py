"""Standalone Python asset evidence checker. No browser, Node, game code or network."""
from pathlib import Path
import struct,json,math,hashlib,datetime
ROOT=Path(__file__).resolve().parent
TYPES={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT2':4,'MAT3':9,'MAT4':16}
COMP={5120:('b',1),5121:('B',1),5122:('h',2),5123:('H',2),5125:('I',4),5126:('f',4)}
def verify_glb(path):
    raw=path.read_bytes();magic,version,total=struct.unpack_from('<4sII',raw)
    assert magic==b'glTF' and version==2 and total==len(raw),(path.name,'header')
    offset=12;doc=None;binary=b''
    while offset<len(raw):
        length,typ=struct.unpack_from('<II',raw,offset);offset+=8;data=raw[offset:offset+length];offset+=length
        assert len(data)==length,'truncated chunk'
        if typ==0x4E4F534A:doc=json.loads(data)
        if typ==0x004E4942:binary=data
    assert doc and offset==len(raw)
    assert all('uri' not in b for b in doc.get('buffers',[])),'external buffer'
    assert all('uri' not in im and 'bufferView' in im for im in doc.get('images',[])),'external image'
    views=doc.get('bufferViews',[]);acc=doc.get('accessors',[])
    for view in views:assert 0<=view.get('byteOffset',0) and view.get('byteOffset',0)+view['byteLength']<=len(binary),'buffer view bounds'
    for a in acc:
        if 'bufferView' not in a:continue
        vi=views[a['bufferView']];fmt,size=COMP[a['componentType']];components=TYPES[a['type']];stride=vi.get('byteStride',size*components);start=a.get('byteOffset',0)
        assert start+(a['count']-1)*stride+size*components<=vi['byteLength'],'accessor bounds'
        if fmt=='f':
            base=vi.get('byteOffset',0)+start
            if stride==size*components:
                vals=struct.iter_unpack('<f',binary[base:base+a['count']*stride]);assert all(math.isfinite(v[0]) for v in vals),'nonfinite float'
            else:
                for i in range(a['count']):assert all(math.isfinite(x) for x in struct.unpack_from('<'+'f'*components,binary,base+i*stride)),'nonfinite float'
    primitive_count=0;meshtris=[];pos_access=set()
    for me in doc.get('meshes',[]):
        tris=0
        for p in me['primitives']:
            primitive_count+=1;assert p.get('mode',4)==4,'unexpected non-triangle primitive'
            pa=p['attributes']['POSITION'];pos_access.add(pa);count=acc[p['indices']]['count'] if 'indices' in p else acc[pa]['count'];assert count%3==0,'triangle index count';tris+=count//3
        meshtris.append(tris)
    nodes=doc.get('nodes',[])
    def instances(node):
        ext=node.get('extensions',{}).get('EXT_mesh_gpu_instancing',{})
        attrs=ext.get('attributes',{})
        if not attrs:return 1
        counts=[acc[i]['count'] for i in attrs.values()];assert len(set(counts))==1 and counts[0]>1,'instance accessor count';return counts[0]
    inst_tris=sum(meshtris[n['mesh']]*instances(n) for n in nodes if 'mesh' in n)
    inst_count=sum(instances(n) for n in nodes if 'mesh' in n)
    all_primitives=sum(len(doc['meshes'][n['mesh']]['primitives']) for n in nodes if 'mesh' in n)
    pos_count=sum(acc[i]['count'] for i in pos_access)
    result={'file':path.name,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'glb_header_and_buffer_bounds':'PASS','all_accessor_floats_finite':'PASS','all_images_embedded':'PASS','mesh_definitions':len(meshtris),'mesh_nodes':sum('mesh' in n for n in nodes),'geometric_mesh_instances':inst_count,'gpu_instance_batches':sum('EXT_mesh_gpu_instancing' in n.get('extensions',{}) for n in nodes),'material_primitive_batches_all_nodes':all_primitives,'material_primitives_per_mesh_definition':primitive_count,'position_vertices_unique_accessors':pos_count,'triangles_mesh_definitions':sum(meshtris),'triangles_all_nodes':inst_tris,'materials':len(doc.get('materials',[])),'embedded_images':len(doc.get('images',[])),'root_nodes':[nodes[i].get('name','') for s in doc.get('scenes',[]) for i in s.get('nodes',[])]}
    if path.name.startswith('buggy'):
        wheels=[n for n in nodes if n.get('name','').startswith('WHEEL_') and 'radius_m' in n.get('extras',{})]
        assert len(wheels)==4,('wheel pivot count',len(wheels));result['four_wheel_pivots']='PASS';result['wheel_pivots']=[{'name':n['name'],'translation':n.get('translation',[0,0,0])} for n in wheels]
        colors=[m.get('pbrMetallicRoughness',{}).get('baseColorFactor') for m in doc.get('materials',[]) if 'sunset orange metallic' in m.get('name','')];result['variant_paint_factor']=colors
    return result

def verify_track():
    d=json.loads((ROOT/'track-centerline.json').read_text());p=d['samples'];N=len(p);spacing=d['sample_spacing_m'];assert len(d['turns'])==12 and len(d['checkpoints'])==48;assert all(len(x['position'])==3 and all(math.isfinite(v) for v in x['position']) for x in p)
    maxgrade=max(abs((p[(i+1)%N]['position'][2]-p[i-1]['position'][2])/(2*spacing)) for i in range(N));join=math.dist(p[0]['position'],p[-1]['position'])
    assert join<spacing*1.12,('seam discontinuity',join,spacing);assert d['height_max_m']-d['height_min_m']>20;assert d['max_bank_deg']>10
    closest=1e10;pair=None
    # Ignore local neighbors within 30 metres along the road, then check crossing risk.
    skip=math.ceil(30/spacing)
    for i in range(0,N,3):
        a=p[i]['position']
        for j in range(i+skip,N,3):
            if min(j-i,N-(j-i))<skip:continue
            b=p[j]['position'];distance=math.hypot(a[0]-b[0],a[1]-b[1])
            if distance<closest:closest=distance;pair=[i,j]
    assert closest>d['road_width_m'],('nonlocal road overlap',closest,pair)
    return {'turn_count':12,'checkpoints':48,'sectors_metadata':3,'centerline_samples':N,'length_m':d['length_m'],'height_min_m':d['height_min_m'],'height_max_m':d['height_max_m'],'height_range_m':d['height_max_m']-d['height_min_m'],'max_bank_deg':d['max_bank_deg'],'max_centerline_grade_percent':100*maxgrade,'seam_step_m':join,'nominal_sample_spacing_m':spacing,'nearest_nonlocal_centerline_distance_m':closest,'nearest_nonlocal_pair':pair,'no_nonlocal_centerline_overlap_at_3_sample_resolution':'PASS','physical_drive_test':'NOT VERIFIED'}

def main():
    report={'time_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'method':'Python stdlib GLB container/accessor/embedding check; discrete geometric route checks. Not Khronos glTF Validator.','assets':[],'failures':[]}
    for p in sorted(ROOT.glob('*.glb')):
        try:report['assets'].append(verify_glb(p))
        except Exception as e:report['failures'].append({'file':p.name,'error':repr(e)})
    try:report['track_geometry']=verify_track()
    except Exception as e:report['failures'].append({'file':'track-centerline.json','error':repr(e)})
    byname={a['file']:a for a in report['assets']}
    if 'world-instanced.glb' in byname and 'world.glb' in byname:
        assert byname['world-instanced.glb']['triangles_all_nodes']==byname['world.glb']['triangles_all_nodes'],'GPU instance geometry mismatch'
        assert byname['world-instanced.glb']['materials']==byname['world.glb']['materials'],'GPU instance material mismatch'
        report['gpu_instancing_preserves_world_triangle_and_material_counts']='PASS'
    if 'track-instanced.glb' in byname and 'track.glb' in byname:
        assert byname['track-instanced.glb']['triangles_all_nodes']==byname['track.glb']['triangles_all_nodes'],'GPU track geometry mismatch'
        assert byname['track-instanced.glb']['materials']==byname['track.glb']['materials'],'GPU track material mismatch'
        report['gpu_instancing_preserves_track_triangle_and_material_counts']='PASS'
    for stem in ['buggy','track','world']:
        stats=json.loads((ROOT/(stem+'-stats.json')).read_text())
        assert byname[stem+'.glb']['triangles_all_nodes']==stats['triangles_evaluated_instances'],stem+' source/export triangle mismatch'
    expected=json.loads((ROOT.parent/'.makefun'/'freshness.json').read_text());assert expected['round']==34489681 and expected['signature']=='a32a455b8cf6ef0ad7ee1bc6afa63e192a67ce62b5ccd2aea527c7907075447c6691d39b86a3b9ab186414702b8230d7';assert expected=={'scheme':'drand-quicknet','chain':'52db9ba70e0cc0f6eaf7803dd07447a1f5477735fd3f661792ba94600c84e971','round':34489681,'signature':'a32a455b8cf6ef0ad7ee1bc6afa63e192a67ce62b5ccd2aea527c7907075447c6691d39b86a3b9ab186414702b8230d7','wallet':'Djtejp9RftVHCK36SGPzAzKR6GQ6STeMyBsi4xHunpj9'};report['freshness_anchor_preserved']='PASS';report['freshness_sha256']=hashlib.sha256((ROOT.parent/'.makefun'/'freshness.json').read_bytes()).hexdigest()
    (ROOT/'asset-verification.json').write_text(json.dumps(report,indent=2))
    print(json.dumps({'assets':[{k:v for k,v in d.items() if k in ['file','bytes','mesh_nodes','triangles_all_nodes','material_primitives_per_mesh_definition']} for d in report['assets']],'failures':report['failures'],'track_geometry':report.get('track_geometry')},indent=2))
    if report['failures']:raise SystemExit(1)
if __name__=='__main__':main()
