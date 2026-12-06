import json
import random
import uuid
from pathlib import Path
from PIL import Image, ImageDraw
from database.db import connect
from config import SYNTHETIC_DIR

CATEGORIES = ['mouse','keyboard','smartphone','water bottle','laptop','monitor','headphones','notebook','pen','cup','desk lamp']
COLORS = {'mouse':'black','keyboard':'grey','smartphone':'blue','water bottle':'green','laptop':'silver','monitor':'black','headphones':'navy','notebook':'yellow','pen':'red','cup':'white','desk lamp':'orange'}
HEX = {'black':'#20242A','grey':'#A9ADB4','blue':'#2F80ED','green':'#27AE60','silver':'#C7CCD1','navy':'#1F3A93','yellow':'#F2C94C','red':'#EB5757','white':'#F8F8F8','orange':'#F2994A'}

def generate_scenes(count=100, seed=2026):
    rng = random.Random(seed)
    created=[]
    for i in range(count):
        scene_id=f'scene_{i+1:04d}_{seed}'
        w,h=640,480
        bg=rng.choice(['#DCE7F0','#E9E1D3','#BFCFD9','#F1F1F1'])
        image=Image.new('RGB',(w,h),bg)
        draw=ImageDraw.Draw(image)
        draw.rectangle([0,int(h*.65),w,h],fill=rng.choice(['#B88A5A','#9C7A4D','#C69C72']))
        n=rng.randint(4,8)
        selected=rng.choices(CATEGORIES,k=n)
        objects=[]
        occupied=[]
        for j,cat in enumerate(selected):
            color=COLORS[cat]
            if cat in ('keyboard','laptop','monitor','notebook'):
                bw,bh=rng.randint(110,190),rng.randint(55,100)
            elif cat in ('water bottle','desk lamp','pen','cup'):
                bw,bh=rng.randint(30,55),rng.randint(65,130)
            else:
                bw,bh=rng.randint(55,105),rng.randint(45,85)
            x=rng.randint(20,w-bw-20); y=rng.randint(260,h-bh-20)
            if any(abs(x-cx)<70 and abs(y-cy)<50 for cx,cy in occupied):
                continue
            occupied.append((x+bw/2,y+bh/2)); rot=rng.choice([0,0,0,15,-15])
            obj={'object_id':f'{scene_id}_{j:02d}','category':cat,'color':color,'x_min':x,'y_min':y,'x_max':x+bw,'y_max':y+bh,'center_x':x+bw/2,'center_y':y+bh/2,'rotation':rot,'visible':True}
            objects.append(obj)
            shape=Image.new('RGBA',(bw,bh),(0,0,0,0)); sd=ImageDraw.Draw(shape)
            hexc=HEX[color]
            if cat=='keyboard': sd.rounded_rectangle([0,0,bw,bh],8,fill=hexc)
            elif cat=='mouse': sd.ellipse([0,0,bw,bh],fill=hexc)
            elif cat=='smartphone': sd.rounded_rectangle([0,0,bw,bh],8,outline=hexc,width=12)
            elif cat=='laptop': sd.rounded_rectangle([5,0,bw-5,bh-10],8,fill=hexc); sd.rectangle([0,bh-10,bw,bh],fill='#70757A')
            elif cat=='monitor': sd.rectangle([10,5,bw-10,bh-25],outline=hexc,width=10); sd.rectangle([bw/2-8,bh-25,bw/2+8,bh],fill=hexc)
            elif cat=='headphones': sd.arc([5,5,bw-5,bh+20],180,360,fill=hexc,width=10)
            elif cat=='notebook': sd.rectangle([0,0,bw,bh],fill=hexc,outline='#555',width=3)
            elif cat=='pen': sd.rectangle([bw/2-4,0,bw/2+4,bh],fill=hexc)
            elif cat=='cup': sd.rounded_rectangle([5,10,bw-5,bh],8,fill=hexc,outline='#777',width=3)
            elif cat=='water bottle': sd.rounded_rectangle([bw/3,0,2*bw/3,bh],8,fill=hexc)
            else: sd.rectangle([5,0,bw-5,bh-20],fill=hexc); sd.ellipse([bw/2-12,bh-20,bw/2+12,bh],fill=hexc)
            if rot: shape=shape.rotate(rot,expand=True,resample=Image.Resampling.BICUBIC)
            image.paste(shape,(int(x),int(y)),shape)
        metadata={'scene_id':scene_id,'width':w,'height':h,'seed':seed,'objects':objects}
        path=SYNTHETIC_DIR/f'{scene_id}.png'; image.save(path)
        with connect() as conn:
            conn.execute('INSERT OR REPLACE INTO synthetic_scenes(scene_id,image_path,width,height,seed,metadata_json) VALUES(?,?,?,?,?,?)',(scene_id,str(path),w,h,seed,json.dumps(metadata)))
            for o in objects:
                conn.execute('INSERT OR REPLACE INTO scene_objects VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',(o['object_id'],scene_id,o['category'],o['color'],o['x_min'],o['y_min'],o['x_max'],o['y_max'],o['center_x'],o['center_y'],o['rotation'],int(o['visible'])))
        created.append(metadata)
    return created
