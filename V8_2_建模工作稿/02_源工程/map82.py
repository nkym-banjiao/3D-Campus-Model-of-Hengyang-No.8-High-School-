import bpy,sys,json
from pathlib import Path
w=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(w/'02_源工程'))
from path8 import run8,routes8
s=bpy.context.scene
s.animation_data_clear();s.timeline_markers.clear()
c=bpy.data.cameras.new('map');c.type='ORTHO';c.ortho_scale=420;c.clip_end=950
o=bpy.data.objects.new('temporary',c);s.collection.objects.link(o);o.location=(0,130,600);s.camera=o
for col in bpy.data.collections:
 if col.name.startswith('47 '):col.hide_render=True
s.render.engine='CYCLES';s.cycles.samples=6;s.cycles.use_denoising=True;s.cycles.max_bounces=2
s.view_settings.exposure=.03
s.render.use_compositing=False;s.render.resolution_percentage=100;s.render.resolution_x=836;s.render.resolution_y=1140
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA';s.render.film_transparent=True
s.render.filepath=str(w/'04_网站/art/plan.png')
bpy.data.objects['展示底面'].hide_render=True
bpy.ops.render.render(write_still=True)
