import json,random,time,subprocess,tempfile
from pathlib import Path
import pframes
from PIL import Image,ImageDraw
import numpy as np
def suite(folder):
    base=Path(pframes.__file__).parent/'assets/demo/excalidraw'
    real=sorted(base.glob('*.png'))
    assert len(real)==42
    yield 'Excalidraw',real
    canvas=Image.new('RGB',(1280,1600),'#eeeeee')
    draw=ImageDraw.Draw(canvas)
    for i in range(80):
        draw.text((40,i*20),f'{i}  build module '+str(i*1234)*20,fill='black')
    paths=[]
    for i in range(16):
        im=canvas.crop((0,0,1280,800))
        d=ImageDraw.Draw(im)
        if i in [2,3]: d.point((75,70),'#ff0000')
        if i==4: d.point((1023,717),'#ededed')
        if i in [5,6]: d.rectangle((310,100,800,450),'#ff3399')
        if 7<=i<=10: im=canvas.crop((0,40*i,1280,800+40*i))
        if i==11:
            for x in range(0,1280,128):
                for y in range(0,800,128):d.point((x,y),'black')
        if i==12: im=Image.new('RGB',im.size,'#010203')
        if i==13: im=Image.fromarray(np.random.default_rng(27).integers(0,256,(800,1280,3),dtype=np.uint8))
        paths.append(folder/f'{i}.png')
        im.save(paths[-1])
    yield 'Mixed',paths

def run(paths,mode,check,folder):
    enc=None
    if mode=='default':enc=pframes.Encoder()
    if mode=='exact':enc=pframes.Encoder(pframes.Config(atlas=True,belief_max_err=0,belief_tile_mean_err=0,scroll='off'))
    pixels=total=metadata=errors=0
    durations=[]
    for i,path in enumerate(paths):
        target=folder/'patch.png'
        target.unlink(missing_ok=True)
        start=time.perf_counter_ns()
        if enc:
            obs=enc.encode_bytes(path.read_bytes())
            images=obs.images()
            info='\n'.join(obs.texts()).encode()
            for j,image in enumerate(images):image.save(folder/f'p{j}.png')
        elif i:
            info=subprocess.check_output(['./platelet','diff',paths[i-1],path,target])
            report=json.loads(info)
        else:
            info=b''
        durations.append((time.perf_counter_ns()-start)/1e6)
        metadata+=len(info)
        if enc:
            pixels+=sum(im.width*im.height for im in images)
            total+=sum((folder/f'p{j}.png').stat().st_size for j in range(len(images)))
        elif i:
            pixels+=report['output_pixels']
            if target.exists():total+=target.stat().st_size
        else:
            pixels+=1280*800
            total+=path.stat().st_size
        if check:
            truth=Image.open(path).convert('RGB')
            if not i: state=truth.copy()
            if enc:
                if obs.scroll: state=enc.belief_image().convert('RGB')
                for j,r in enumerate(obs.regions):
                    if obs.atlas is not None:
                        x,y=obs.atlas_layout[j]
                        patch=obs.atlas.crop((x,y,x+r.w,y+r.h))
                    else:patch=r.image
                    state.paste(patch,(r.x,r.y))
            elif i and report['regions']:
                atlas=Image.open(target).convert('RGB')
                for r in report['regions']:
                    x,y=r['atlas_x'],r['atlas_y']
                    state.paste(atlas.crop((x,y,x+r['w'],y+r['h'])),(r['x'],r['y']))
            errors+=int(state.tobytes()!=truth.tobytes())
    return dict(pixels=pixels,full_pixels=len(paths)*1280*800,PNG=total,text=metadata,errors=errors if check else None,ms=durations)
rng=random.Random(15)
with tempfile.TemporaryDirectory() as tmp,open('vision.jsonl','w') as out:
    for name,paths in suite(Path(tmp)):
        for n in range(-1,5):
            modes=['platelet','exact','default']
            rng.shuffle(modes)
            for mode in modes:
                result=run(paths,mode,n<0,Path(tmp))
                print(json.dumps(dict(case=name,tool=mode,trial=n,**result)),file=out,flush=True)
                if n<0: print(name,mode,result['errors'],result['pixels'],flush=True)
