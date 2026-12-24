import bpy, sys, math, os, time
from mathutils import Vector
a=dict(x.split('=',1) for x in sys.argv[sys.argv.index('--')+1:])
blend=a['blend']; t0=time.time()
if not os.path.exists(blend):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=a['glb'], merge_vertices=False, import_shading='NORMALS')
    bpy.ops.wm.save_as_mainfile(filepath=blend)
else:
    bpy.ops.wm.open_mainfile(filepath=blend, use_scripts=False)
sc=bpy.context.scene; print('load',round(time.time()-t0,1))
SM=('M_Kitchen_Surface_86',)
def rebuild(m,kind):
    m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
    o=nt.nodes.new('ShaderNodeOutputMaterial'); L=nt.links.new
    lp=nt.nodes.new('ShaderNodeLightPath'); mx=nt.nodes.new('ShaderNodeMixShader'); tr=nt.nodes.new('ShaderNodeBsdfTransparent')
    if kind=='thin':
        g=nt.nodes.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value=0.0
        fr=nt.nodes.new('ShaderNodeFresnel'); fr.inputs['IOR'].default_value=1.45
        tr.inputs['Color'].default_value=(.95,.975,.965,1)
        gt=nt.nodes.new('ShaderNodeMath'); gt.operation='MULTIPLY'
        inv=nt.nodes.new('ShaderNodeMath'); inv.operation='SUBTRACT'; inv.inputs[0].default_value=1; L(lp.outputs['Is Shadow Ray'],inv.inputs[1])
        L(fr.outputs[0],gt.inputs[0]); L(inv.outputs[0],gt.inputs[1]); L(gt.outputs[0],mx.inputs[0]); L(tr.outputs[0],mx.inputs[1]); L(g.outputs[0],mx.inputs[2]); L(mx.outputs[0],o.inputs[0])
    elif kind=='smoked':
        p=nt.nodes.new('ShaderNodeBsdfPrincipled'); p.inputs['Base Color'].default_value=(.01,.01,.012,1); p.inputs['Roughness'].default_value=.04; L(p.outputs[0],o.inputs[0])
nh=ng=nc=0
for m in bpy.data.materials:
    n=m.name; bc=None
    pb=next((x for x in (m.node_tree.nodes if m.node_tree else []) if x.type=='BSDF_PRINCIPLED'),None)
    if pb: bc=tuple(pb.inputs['Base Color'].default_value)[:3]; al=pb.inputs['Alpha']
    if n.startswith(SM): rebuild(m,'smoked'); ng+=1
    elif pb and bc[0]>.99 and bc[1]<.01 and bc[2]>.99 and not pb.inputs['Base Color'].is_linked: rebuild(m,'thin'); ng+=1
    elif n.startswith(('M_Window_Surface_57','M_Vent_Surface_102','M_Cylinder_Surface')) or 'SM_Frame_Door_01_Part' in n and pb and not al.is_linked and al.default_value<.5: rebuild(m,'thin'); ng+=1
    elif n.startswith('M_Curtain') and pb:
        nt=m.node_tree; L=nt.links.new; out=next(x for x in nt.nodes if x.type=='OUTPUT_MATERIAL')
        tl=nt.nodes.new('ShaderNodeBsdfTranslucent'); mx=nt.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value=.5
        bcI=pb.inputs['Base Color']
        if bcI.is_linked: L(bcI.links[0].from_socket,tl.inputs['Color'])
        src=out.inputs['Surface'].links[0].from_socket
        if al.is_linked:
            asrc=al.links[0].from_socket; tr=nt.nodes.new('ShaderNodeBsdfTransparent'); mx2=nt.nodes.new('ShaderNodeMixShader')
            L(asrc,mx2.inputs[0]); L(tr.outputs[0],mx2.inputs[1]); L(tl.outputs[0],mx2.inputs[2]); L(src,mx.inputs[1]); L(mx2.outputs[0],mx.inputs[2])
        else: L(src,mx.inputs[1]); L(tl.outputs[0],mx.inputs[2])
        L(mx.outputs[0],out.inputs['Surface']); nc+=1
for o in bpy.data.objects:
    if o.type=='MESH' and any(s.material and s.material.name.startswith('HDRI_') for s in o.material_slots): o.hide_render=True; nh+=1
print('hidden dome',nh,'glass',ng,'curtain',nc)
# небо
w=bpy.data.worlds.new('W'); sc.world=w; w.use_nodes=True; nt=w.node_tree; L=nt.links.new
bg=nt.nodes['Background']; bg.inputs[1].default_value=float(a.get('sky','1.0'))
e=nt.nodes.new('ShaderNodeTexEnvironment'); e.image=bpy.data.images.load(a['hdr'])
mp=nt.nodes.new('ShaderNodeMapping'); tc=nt.nodes.new('ShaderNodeTexCoord'); mp.inputs['Rotation'].default_value[2]=math.radians(float(a.get('skyrot','0')))
mn=nt.nodes.new('ShaderNodeVectorMath'); mn.operation='MINIMUM'; mn.inputs[1].default_value=(6,6,6)
L(tc.outputs['Generated'],mp.inputs[0]); L(mp.outputs[0],e.inputs[0]); L(e.outputs[0],mn.inputs[0]); L(mn.outputs[0],bg.inputs[0])
suns=[o for o in bpy.data.objects if o.type=='LIGHT']
for i,s in enumerate(suns):
    d=s.matrix_world.to_quaternion()@Vector((0,0,-1)); print('sun',s.name,[round(v,2) for v in d])
    s.data.energy=float(a.get('sun','6')) if i==0 else 0; s.data.angle=math.radians(.6); s.data.color=(1,.93,.84)
cams=sorted([o for o in bpy.data.objects if o.type=='CAMERA'],key=lambda o:o.name)
for i,c in enumerate(cams): print('cam',i+1,c.name,[round(v,2) for v in c.matrix_world.translation],round(math.degrees(c.data.angle),1))
c=cams[int(a.get('cam','3'))-1]; sc.camera=c
if a.get('pano'):
    x,y,z,yaw=map(float,a['pano'].split(',')); cd=bpy.data.cameras.new('P'); cd.type='PANO'; cd.panorama_type='EQUIRECTANGULAR'
    po=bpy.data.objects.new('P',cd); sc.collection.objects.link(po); po.location=(x,y,z); po.rotation_euler=(math.pi/2,0,math.radians(yaw)); cd.clip_start=.02; sc.camera=po
pr=bpy.context.preferences.addons['cycles'].preferences; D=a.get('dev','CUDA'); pr.compute_device_type='NONE' if D=='CPU' else D; pr.get_devices()
for d in pr.devices: d.use=(d.type==D)
print('dev',[(d.name,d.type) for d in pr.devices if d.use])
sc.render.engine='CYCLES'; cy=sc.cycles; cy.device='CPU' if D=='CPU' else 'GPU'; cy.samples=int(a.get('spp','64')); cy.use_adaptive_sampling=True; cy.adaptive_threshold=.01
cy.use_denoising=True; cy.denoiser='OPENIMAGEDENOISE'; cy.denoising_use_gpu=False; cy.denoising_prefilter='FAST'; cy.denoising_quality='BALANCED'; cy.denoising_input_passes='RGB_ALBEDO_NORMAL'
cy.max_bounces=12; cy.diffuse_bounces=8; cy.glossy_bounces=6; cy.transparent_max_bounces=24; cy.sample_clamp_indirect=8; cy.caustics_reflective=False; cy.caustics_refractive=False
sc.render.threads_mode='FIXED'; sc.render.threads=6
W,H=map(int,a.get('res','960x540').split('x')); sc.render.resolution_x=W; sc.render.resolution_y=H; sc.render.resolution_percentage=100
sc.view_settings.view_transform='AgX'; sc.view_settings.look=a.get('look','AgX - Medium High Contrast'); sc.view_settings.exposure=float(a.get('ev','0'))
wb=a.get('wb')
if wb: sc.view_settings.use_white_balance=True; sc.view_settings.white_balance_temperature=float(wb)
sc.render.image_settings.file_format='PNG'; sc.render.filepath=a['out']
t=time.time(); bpy.ops.render.render(write_still=True); print('RENDER sec',round(time.time()-t,1))
