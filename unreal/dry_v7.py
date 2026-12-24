# Kalit v7/v8: сухой прогон без Unreal. kalit_interior.py выполняется на заглушке модуля unreal: ловятся ошибки Python,
# считаются места предметов, пересечения мебели, расстояние от объективов; с --shots — грубые кадры с каждой камеры.
#   python dry_v7.py [--shots папка] [--cam 03,05] [--fast — без камер]
# v8: KALIT_SLOTS=furniture_slots_v8.json (слоты с мебелью Y-3D) и KALIT_LIGHT=y3d
import sys, os, tempfile, json, glob, math, runpy, types
from itertools import product
from unittest.mock import MagicMock
sys.stdout.reconfigure(encoding='utf-8')
U=os.path.dirname(os.path.abspath(__file__)); PROJ='C:/Users/USER/Documents/Unreal Projects/KalitShowroom/'; TMP=os.path.join(tempfile.gettempdir(),'kalit_dry').replace('\\','/')+'/'
os.makedirs(TMP+'Saved',exist_ok=True)
sys.path.insert(0,U)
class Vec:
    def __init__(s,x=0,y=0,z=0): s.x,s.y,s.z=float(x),float(y),float(z)
class Rot:
    def __init__(s,roll=0,pitch=0,yaw=0): s.roll,s.pitch,s.yaw=roll,pitch,yaw
class Slot:
    def __init__(s,n): s.material_slot_name=n; s.material_interface=None
class StaticMesh:
    def __init__(s,path,lo,hi,slots): s.path,s.lo,s.hi=path,lo,hi; s.static_materials=[Slot(n) for n in slots]
    def get_bounding_box(s): return types.SimpleNamespace(min=Vec(*s.lo),max=Vec(*s.hi))
    def get_editor_property(s,k): return types.SimpleNamespace(get_editor_property=lambda q:False)
    def set_material(s,i,m): assert m is not None
    def get_name(s): return s.path.split('/')[-1].split('.')[0]
    def get_path_name(s): return s.path
M={}
SRC={}
def js(p):
    if not p.endswith('.glb'): return json.load(open(p,encoding='utf-8'))
    with open(p,'rb') as f:
        import struct; h=f.read(20); return json.loads(f.read(struct.unpack('<I',h[12:16])[0]))
def gl(p,folder,single):
    g=js(p); r=[]
    for n in g['nodes']:
        if 'mesh' not in n: continue
        x,y,z,w=n.get('rotation',[0,0,0,1]); R=[[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]]
        t=n.get('translation',[0,0,0]); q=[]; sl=[]
        for pr in g['meshes'][n['mesh']]['primitives']:
            a=g['accessors'][pr['attributes']['POSITION']]; sl.append(g['materials'][pr['material']]['name'])
            q+=[[sum(R[i][k]*c[k] for k in range(3))+t[i] for i in range(3)] for c in product(*zip(a['min'],a['max']))]
        lo=[min(v[i] for v in q)*100 for i in (0,2,1)]; hi=[max(v[i] for v in q)*100 for i in (0,2,1)]
        nm=os.path.splitext(os.path.basename(p))[0] if single else n['name']
        m=StaticMesh(folder+'/%s.%s'%(nm,nm),lo,hi,sl); M[m.path]=m; r.append(m); SRC[m.path]=(p,n['name'])
    return r
for p in glob.glob(PROJ+'SourceModels/interior/*.gltf'): gl(p,'/Game/Interior/Gen/'+os.path.basename(p)[:-5],True)
for p in glob.glob(PROJ+'SourceModels/interior_v7*/*.gltf'): gl(p,'/Game/Interior/Gen7/'+os.path.basename(p)[:-5],True)
for p in glob.glob(PROJ+'SourceModels/furniture/*/*.gltf'): gl(p,'/Game/Interior/PH/'+p.replace('\\','/').split('/')[-2],False)
lib=json.load(open(PROJ+'Saved/kalit_library.json',encoding='utf-8'))
for m in json.load(open(U+'/../assets-inbox/catalog.json',encoding='utf-8')):
    if m['kind']!='gltf': continue
    c=PROJ+'SourceModels/abo/%s/%s.glb'%(m['name'],m['name']); r=gl(c if os.path.exists(c) else m['path'],'/Game/Library/'+m['name'],False)
    if m['name'] not in lib: lib[m['name']]={'meshes':[x.path for x in r],'min_cm':[min(x.lo[i] for x in r) for i in range(3)],'max_cm':[max(x.hi[i] for x in r) for i in range(3)]}
    else:          # уже в Unreal: пути мешей — из библиотеки, геометрия — из исходного glTF (имя меша = имя узла; один к одному — напрямую)
        by={x.path.split('.')[-1]:x for x in r}
        for q in lib[m['name']]['meshes']:
            x=by.get(q.split('.')[-1]) or (r[0] if len(r)==1==len(lib[m['name']]['meshes']) else None)
            if x: M[q]=x; SRC[q]=SRC[x.path]
for e in lib.values():
    for q in e['meshes']: M.setdefault(q,StaticMesh(q,e['min_cm'],e['max_cm'],['x']))
json.dump(lib,open(TMP+'Saved/kalit_library.json','w',encoding='utf-8'))
ACT=[]
class Actor:
    def __init__(s,o,l,r): s.o,s.l,s.r,s.s,s.label=o,l,r,Vec(1,1,1),''; s.static_mesh_component=MagicMock(); s.static_mesh_component.static_mesh=o; s.static_mesh_component.get_num_materials.return_value=0; ACT.append(s); s.mm=MagicMock()
    def __getattr__(s,k): return getattr(s.__dict__['mm'],k)
    def set_actor_label(s,v): s.label=v
    def set_actor_scale3d(s,v): s.s=v
    def get_actor_scale3d(s): return s.s
    def get_actor_location(s): return s.l
    def get_actor_rotation(s): return s.r
    def set_actor_location(s,v,*a): s.l=v
    def box(s):
        o=s.o; r=math.radians(-s.r.roll); a=math.radians(s.r.yaw); P=[]
        for X,Y,Z in product(*zip(o.lo,o.hi)):
            X,Y,Z=X*s.s.x,Y*s.s.y,Z*s.s.z
            Y,Z=Y*math.cos(r)-Z*math.sin(r),Y*math.sin(r)+Z*math.cos(r); X,Y=X*math.cos(a)-Y*math.sin(a),X*math.sin(a)+Y*math.cos(a)
            P.append((X+s.l.x,Y+s.l.y,Z+s.l.z))
        return [min(p[i] for p in P) for i in range(3)],[max(p[i] for p in P) for i in range(3)]
    def get_actor_bounds(s,_):
        l,h=s.box(); return Vec(*[(l[i]+h[i])/2 for i in range(3)]),Vec(*[(h[i]-l[i])/2 for i in range(3)])
u=MagicMock(name='unreal'); u.StaticMesh=StaticMesh; u.Vector=Vec; u.Rotator=Rot; u.WorldSettings=type('WS',(),{}); u.LinearColor=lambda *a:a
u.Paths.project_dir.return_value=PROJ; u.Paths.project_saved_dir.return_value=TMP+'Saved'; u.Paths.convert_relative_path_to_full.side_effect=lambda x:x
A=u.EditorAssetLibrary; A.does_asset_exist.return_value=True; A.does_directory_exist.side_effect=lambda d: not d.startswith(('/Game/Fab','/Game/Mega','/Game/Quix','/Game/MSP')); A.does_directory_have_assets.return_value=True
A.list_assets.side_effect=lambda d,**k:[p for p in M if p.startswith(d+'/')]
TC=type('TextureCube',(),{'get_name':lambda s:'T_Kalit_Sky'}); u.TextureCube=TC          # небо HDR (KALIT_LIGHT=y3d) — есть, если лежит файл
u.load_asset.side_effect=lambda p: M.get(p) or (TC() if p.endswith('T_Kalit_Sky') and os.path.exists(PROJ+'SourceTextures/interior/T_Kalit_Sky.hdr') else MagicMock(name=p))
sub=MagicMock(); sub.spawn_actor_from_object.side_effect=lambda o,l,r:Actor(o,l,r); sub.spawn_actor_from_class.side_effect=lambda c,l,r=None:Actor(None,l,r); sub.get_all_level_actors.return_value=[]
sub.get_editor_world.return_value.get_path_name.return_value='/Game/Interior/L_Interior.L_Interior'
u.get_editor_subsystem.return_value=sub
sys.modules['unreal']=u
src=open(U+'/kalit_interior.py',encoding='utf-8').read().replace("LIB_JSON = os.path.join(PROJ, 'Saved'","LIB_JSON = os.path.join(%r, 'Saved'"%TMP)
os.environ['KALIT_REPO']=os.path.abspath(U+'/..')
g={'__file__':U+'/kalit_interior.py','__name__':'kalit_dry'}
exec(compile(src,'kalit_interior.py','exec'),g)
rep=g['log']; errs=[l for l in rep if any(k in l for k in ('ОШИБКА','НЕ импорт','НЕТ МЕШЕЙ','нет в библиотеке','→None','нет файла'))]
print('\n'.join(errs) or 'скрипт сцены: без ошибок')
import numpy as np, io
from PIL import Image
sys.path.insert(0,U)
COL={'travertine':(.83,.79,.73),'smoked':(.30,.25,.21),'oak':(.73,.64,.52),'metal_black':(.1,.1,.11),'black_glass':(.04,.04,.05),'screen':(.03,.03,.04),'steel':(.6,.62,.64),'gunmetal':(.3,.29,.27),'floor':(.72,.63,.51),'sheer':(.95,.95,.94),'linen_curtain':(.9,.88,.84),'plaster':(.92,.91,.89),'ceiling':(.94,.94,.93),'stone_out':(.5,.5,.5),'ceramic_dark':(.2,.19,.18),'ceramic_sand':(.74,.69,.61),'soil':(.2,.15,.12),'lemon_scan':(.85,.7,.2),'glass':None,'window_glass':None}
CACHE={}
def rd(p,name):
    """точки, нормали, UV, треугольники, карта цвета (или имя материала) каждого куска меша; оси Unreal, см"""
    if (p,name) in CACHE: return CACHE[p,name]
    import abo_prepare as ap
    if p.endswith('.glb') and os.path.basename(p).startswith('y3d_'):      # предметы Y-3D (y3d_prepare.py): один узел, кусок на материал
        G,blob=ap.read_glb(p); r=[]
        for q in G['meshes'][0]['primitives']:
            at=q['attributes']; A=lambda k:ap.accessor(G,blob,at[k]).astype(float); mt=G['materials'][q['material']]; bt=mt.get('pbrMetallicRoughness',{}).get('baseColorTexture'); c=mt['name']
            if bt is not None:
                v=G['bufferViews'][G['images'][G['textures'][bt['index']]['source']]['bufferView']]; o=v.get('byteOffset',0)
                c=np.asarray(Image.open(io.BytesIO(blob[o:o+v['byteLength']])).convert('RGB').resize((1024,1024)))/255
            r.append((A('POSITION'),A('NORMAL'),A('TEXCOORD_%d'%(bt or {}).get('texCoord',0)),ap.accessor(G,blob,q['indices']).astype(int).reshape(-1,3),c))
    elif p.endswith('.glb'):
        V,N,UV,T,m,tx=ap.load(p); im=np.asarray(Image.open(io.BytesIO(tx[m['pbrMetallicRoughness']['baseColorTexture']['index']][1])).convert('RGB').resize((1024,1024)))/255
        r=[(V,N,UV,T,im)]
    else:
        import base64
        G=js(p); d=os.path.dirname(p); B=[base64.b64decode(b['uri'].split(',',1)[1]) if b['uri'].startswith('data:') else open(os.path.join(d,b['uri']),'rb').read() for b in G['buffers']]
        assert len(B)==1; r=[]
        n=next(x for x in G['nodes'] if x['name']==name); L=ap.local(n)
        for q in G['meshes'][n['mesh']]['primitives']:
            a=q['attributes']; A=lambda k:ap.accessor(G,B[0],k).astype(float); mt=G['materials'][q['material']]; c=mt['name']; bt=mt.get('pbrMetallicRoughness',{}).get('baseColorTexture')
            if bt is not None: c=np.asarray(Image.open(os.path.join(d,G['images'][G['textures'][bt['index']]['source']]['uri'])).convert('RGB').resize((1024,1024)))/255
            r.append((A(a['POSITION'])@L[:3,:3].T+L[:3,3],A(a['NORMAL'])@L[:3,:3].T,A(a['TEXCOORD_0']),A(q['indices']).astype(int).reshape(-1,3),c))
    CACHE[p,name]=[((V*100)[:,[0,2,1]],N[:,[0,2,1]],UV,T,c) for V,N,UV,T,c in r]; return CACHE[p,name]
def rotm(a):
    r,y=math.radians(-a.r.roll),math.radians(a.r.yaw); X=np.array([[1,0,0],[0,math.cos(r),-math.sin(r)],[0,math.sin(r),math.cos(r)]]); Y=np.array([[math.cos(y),-math.sin(y),0],[math.sin(y),math.cos(y),0],[0,0,1]]); return Y@X
def parts(a):
    if a.o.path not in SRC: return
    R=rotm(a); s=np.array([a.s.x,a.s.y,a.s.z]); t=np.array([a.l.x,a.l.y,a.l.z-600])
    for V,N,UV,T,c in rd(*SRC[a.o.path]): yield (V*s)@R.T+t,N@R.T,UV,T,c
G0=np.random.default_rng(0)
def sample(V,N,UV,T,cnt):
    i=np.repeat(np.arange(len(T)),cnt); s,t=G0.random(len(i)),G0.random(len(i)); m=s+t>1; s[m],t[m]=1-s[m],1-t[m]; w=np.stack([1-s-t,s,t],1)[:,:,None]
    return (V[T[i]]*w).sum(1),(N[T[i]]*w).sum(1),(UV[T[i]]*w).sum(1)
inside=[a for a in ACT if isinstance(a.o,StaticMesh) and not a.label.startswith(('Tree','Shrub','City','LED'))]
def w(a): l,h=a.box(); return '%-16s x %.2f..%.2f  z %.2f..%.2f  y %.3f..%.3f  %s'%(a.label,l[0]/100,h[0]/100,l[1]/100,h[1]/100,l[2]/100-6,h[2]/100-6,a.o.get_name()[:40])
print('\n'.join(w(a) for a in inside))
# --- пересечения: общие клетки 2 см у поверхностей разных предметов
key=lambda a:a.label.split('_')[0]+('_'+a.label.split('_')[1] if a.label.startswith(('Chair_','Extra_','Curtain_','Sheer_')) else '')
occ={}; PT={}
for a in inside:
    if a.label in ('Shell','CurtainRail'): continue
    for V,N,UV,T,c in parts(a) or ():
        A=V[T]; ar=np.linalg.norm(np.cross(A[:,1]-A[:,0],A[:,2]-A[:,0]),axis=1)/2; P,_,_=sample(V,N,UV,T,np.minimum(400000,np.ceil(ar/1.5)).astype(int))
        PT.setdefault(key(a),[]).append(P.astype(np.float32)); occ.setdefault(key(a),[]).append(np.unique(np.floor(P/2).astype(int),axis=0))
occ={k:set(map(tuple,np.concatenate(v))) for k,v in occ.items()}; names=sorted(occ); bad=0
nm={'Extra_%d'%i:c['model'] for i,c in enumerate(g['load_slots']()[0]['extra'])}
LEAN=({'KitchenDecor','KitchenRun'},{'wooden_cutting_board','KitchenRun'},{'wooden_cutting_board','KitchenDecor'})      # прислонены к фартуку — так и задумано
for i,x in enumerate(names):
    for y in names[i+1:]:
        q=occ[x]&occ[y]
        x_,y_=nm.get(x,x),nm.get(y,y)
        if not q or {x_,y_} in LEAN: continue
        zz=np.array(list(q)); h=(zz[:,2].max()-zz[:,2].min()+1)*2; print('касание' if h<=4 else 'ПЕРЕСЕЧЕНИЕ',x_,'/',y_,'клеток',len(q),'высота %d см, y от %d см'%(h,zz[:,2].min()*2)); bad+=h>4
print('пересечений выше 4 см:',bad)
# --- что висит в воздухе: наименьший просвет между низом предмета и тем, что под ним (клетки 1.5 см)
def cells(P): return np.floor(P[:,0]/1.5).astype(np.int64)*100000+np.floor(P[:,1]/1.5).astype(np.int64)
PT={k:np.concatenate(v) for k,v in PT.items()}
for x in names:
    P=PT[x]; lo=P[:,2].min()
    if lo<3 or x in ('Pendant','Picture','Curtain_0','Curtain_1','Curtain_2','Sheer_0','Sheer_1'): continue
    c=cells(P); s_=np.argsort(P[:,2]); uc,ix=np.unique(c[s_],return_index=True); low=P[s_][ix,2]; best=(1e9,'')
    for y in names:
        if y==x: continue
        Q=PT[y]; l,h=P.min(0),P.max(0); Q=Q[(Q[:,0]>l[0]-2)&(Q[:,0]<h[0]+2)&(Q[:,1]>l[1]-2)&(Q[:,1]<h[1]+2)&(Q[:,2]<h[2])]
        if not len(Q): continue
        q=cells(Q); m=np.isin(q,uc); Q,q=Q[m],q[m]; d=low[np.searchsorted(uc,q)]-Q[:,2]; d=d[d>-1.5]
        if len(d) and d.min()<best[0]: best=(d.min(),nm.get(y,y))
    if not -1.5<best[0]<.6: print('просвет под',nm.get(x,x),'%.1f см над %s'%best)
# --- проходы: просвет на плане между силуэтами (всё, что ниже 2 м), в метрах
from scipy.spatial import cKDTree
from scipy.ndimage import distance_transform_edt, label
def plan(k,h=200):
    P=PT[k]; P=P[(P[:,2]>3)&(P[:,2]<h)][:,:2]; return np.unique(np.round(P).astype(int),axis=0)/100
PL={k:plan(k) for k in names}; PL={k:v for k,v in PL.items() if len(v)}; chairs=[k for k in names if k.startswith('Chair_')]
def gap(a,b): return float(cKDTree(PL[a]).query(PL[b])[0].min())
LIM=[('остров — диван','Island','Sofa',.8),('кухня — остров','KitchenRun','Island',.85),('шкаф — диван','KitchenTall','Sofa',.8),('диван — журнальный стол','Sofa','CoffeeTable',.34),
 ('журнальный стол — ТВ-тумба','CoffeeTable','TVWall',.6),('оттоманка — ТВ-тумба','Sofa','TVWall',.8),('кресло — журнальный стол','Armchair','CoffeeTable',.3),('кресло — ТВ-тумба','Armchair','TVWall',.2),
 ('обеденный стол — остров','DiningTable','Island',.55),('обеденный стол — диван','DiningTable','Sofa',.8)]
tight=0
def say_(t,v,m):
    global tight
    tight+=v<m-.005; print('%s %s: %.2f м%s'%('ПРОХОД' if v>=m-.005 else 'ТЕСНО',t,v,'' if v>=m-.005 else ' (надо %.2f)'%m))
for t,a,b,m in LIM: say_(t,gap(a,b),m)
if chairs: say_('задвинутые стулья — диван',min(gap(c,'Sofa') for c in chairs),.55)
tab=PL['DiningTable'].mean(0)
for c in chairs:      # насколько стул отъезжает от стола, пока во что-нибудь не упрётся
    d_=PL[c].mean(0)-tab; d_/=np.linalg.norm(d_); oth=cKDTree(np.concatenate([PL[k] for k in names if k in PL and k not in (c,'DiningTable','Rug','TableDecor') and not k.startswith('Extra_')])); s_=0
    while s_<.8 and oth.query(PL[c]+d_*(s_+.02))[0].min()>.02 and (PL[c]+d_*(s_+.02)).min()>.02 and (PL[c]+d_*(s_+.02))[:,1].max()<4.95: s_+=.02
    say_('%s отодвигается на'%c,s_,.3)
# самый широкий сквозной путь от двери в холл: «человек» — круг растущего диаметра
free=np.ones((600,500),bool)
for k,v in PL.items():
    if k in ('Rug',) or k.startswith(('Curtain','Sheer')): continue
    q=np.round(v*100).astype(int); q=q[(q[:,0]>=0)&(q[:,0]<600)&(q[:,1]>=0)&(q[:,1]<500)]; free[q[:,0],q[:,1]]=False
pad=np.pad(free,1); pad[451:541,0]=True; pad[601,51:141]=True; dist=distance_transform_edt(pad)[1:-1,1:-1]/100
def way(b,a=(495,40)):
    best=0
    for w_ in np.arange(.3,1.2,.02):
        l_=label(dist>=w_/2)[0]; A_=l_[a[0]-25:a[0]+25,a[1]:a[1]+45]; B_=l_[max(b[0]-25,0):b[0]+25,max(b[1]-25,0):b[1]+25]
        if (set(A_[A_>0])&set(B_[B_>0])): best=w_
    return best
for t,b,m in (('дверь холла → кухня',(180,105),.8),('дверь холла → столовая',(225,275),.8),('дверь холла → дверь спальни',(545,95),.8),('дверь холла → диван и ТВ',(475,215),.8)): say_(t,way(b),m)
print('тесных мест:',tight)
# --- камеры
if '--fast' in sys.argv: sys.exit(1 if errs or bad or tight else 0)
cams=json.load(open(U+'/cameras_v7.json',encoding='utf-8')); out=sys.argv[sys.argv.index('--shots')+1] if '--shots' in sys.argv else None
only=sys.argv[sys.argv.index('--cam')+1].split(',') if '--cam' in sys.argv else None
for a in [a for a in ACT if a.label.startswith('CAM') and (not only or any(k in a.label for k in only))]:
    c=cams[a.label]; tall=c.get('portrait'); W,H=(576,720) if tall else (960,540); sw=24.0 if tall else 36.0; f=c['lens']/sw*W; y,pt=math.radians(a.r.yaw),math.radians(a.r.pitch)
    fw=np.array([math.cos(y)*math.cos(pt),math.sin(y)*math.cos(pt),math.sin(pt)]); rt=np.array([-math.sin(y),math.cos(y),0]); up=np.cross(fw,rt); o=np.array([a.l.x,a.l.y,a.l.z-600]); Z=np.full(W*H,1e9); I=np.ones((W*H,3))*[.80,.88,.95]; near={}
    for b in inside:
        dmin=1e9
        for V,N,UV,T,c_ in parts(b) or ():
            if isinstance(c_,str) and ('glass' in c_ and c_!='black_glass'): continue
            P=V-o; d=P@fw; dmin=min(dmin,np.linalg.norm(P,axis=1).min()); vt=d[T]; k=vt.max(1)>2
            if not k.any(): continue
            T=T[k]; vt=np.maximum(vt[k],4); A=V[T]; cr=np.cross(A[:,1]-A[:,0],A[:,2]-A[:,0]); ar=np.linalg.norm(cr,axis=1)/2
            sx=(P[T]@rt)/vt*f; sy=(P[T]@up)/vt*f; vis=(sx.min(1)<W/2)&(sx.max(1)>-W/2)&(sy.min(1)<H/2)&(sy.max(1)>-H/2); T,ar,vt=T[vis],ar[vis],vt[vis]
            if not len(T): continue
            cnt=np.minimum(3000000,ar*(f/vt.min(1))**2*2.2+G0.random(len(T))).astype(int)
            if cnt.sum()>9e6: cnt=(cnt*(9e6/cnt.sum())+G0.random(len(T))).astype(int)
            p,n,uv=sample(V,N,UV,T,cnt); q=p-o; d=q@fw; g_=d>2; q,d,n,uv=q[g_],d[g_],n[g_],uv[g_]; X=(q@rt/d*f+W/2).astype(int); Y=(H/2-q@up/d*f).astype(int); ok=(X>=0)&(X<W)&(Y>=0)&(Y<H); px=(Y*W+X)[ok]; d,n,uv=d[ok],n[ok],uv[ok]
            if isinstance(c_,str) and c_=='sheer': keep=G0.random(len(px))<.35; px,d,n,uv=px[keep],d[keep],n[keep],uv[keep]
            n=n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9); sh=.55+.25*np.abs(n[:,2])+.22*np.clip(n@np.array([-.35,.75,.55]),-.6,1)
            col=(np.array(COL.get(c_) or (.8,.78,.74))[None] if isinstance(c_,str) else c_[(uv[:,1]%1*1023).astype(int),(uv[:,0]%1*1023).astype(int)])*sh[:,None]
            s_=np.argsort(-d); px,d,col=px[s_],d[s_],col[s_]; b_=d<Z[px]+.0; Z[px[b_]]=np.minimum(Z[px[b_]],d[b_]); last=np.full(W*H,-1); last[px[b_]]=np.nonzero(b_)[0]; u_=np.nonzero(last>=0)[0]; Z[u_]=d[last[u_]]; I[u_]=col[last[u_]]
        near[key(b)]=min(near.get(key(b),1e9),dmin)
    print(a.label,'ближе всего:',', '.join('%s %.0f см'%(nm.get(k,k),v) for k,v in sorted(near.items(),key=lambda x:x[1])[:3]),'| кадра ближе 70 см: %.1f%%'%((Z<70).mean()*100))
    if out: os.makedirs(out,exist_ok=True); Image.fromarray((np.clip(I,0,1).reshape(H,W,3)*255).astype(np.uint8)).save(out+'/'+a.label+'.png')
sys.exit(1 if errs or bad or tight else 0)
