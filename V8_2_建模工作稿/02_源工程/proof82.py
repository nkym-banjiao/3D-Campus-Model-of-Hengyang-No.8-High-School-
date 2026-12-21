import bpy,sys
from pathlib import Path
s=bpy.context.scene
D=Path(__file__).resolve().parent.parent/'03_校对'/'成图'
args=sys.argv[sys.argv.index('--')+1:];tag=args.pop(0);w=int(args.pop(0));n=int(args.pop(0))
s.render.engine='CYCLES';s.cycles.samples=n;s.cycles.use_denoising=True;s.cycles.device='CPU';s.cycles.max_bounces=6;s.cycles.transparent_max_bounces=10
s.render.use_persistent_data=True;s.render.use_compositing=False;s.render.resolution_percentage=100;s.render.resolution_x=w;s.render.resolution_y=w*9//16
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='8'
s.render.use_border=False;s.render.film_transparent=False
cams={m.frame:m.camera for m in s.timeline_markers};ev={}
for a in args:
 s.frame_set(int(a));ev[a]=s.view_settings.exposure
s.animation_data_clear();s.timeline_markers.clear()
for a in args:
 s.camera=cams[int(a)];s.view_settings.exposure=ev[a]
 print('SHOT',s.camera.name,ev[a],flush=True)
 s.render.filepath=str(D/(tag+'_'+a+'.png'));bpy.ops.render.render(write_still=True)
