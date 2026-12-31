"""Package the actual CAD rendered frames into an MJPEG AVI motion demo."""
from pathlib import Path
from PIL import Image
import io,struct
root=Path(__file__).resolve().parent
frames=root/'RenderedFrames'; seq=list(range(30,61,2))+list(range(60,-1,-2))+list(range(0,31,2))
seq=[30]*7+seq+[30]*7
W,H=1280,720;fps=12
jpegs=[]
for k in seq:
 im=Image.open(frames/f'pose_{k:02}.png').convert('RGB');buf=io.BytesIO();im.save(buf,format='JPEG',quality=88);jpegs.append(buf.getvalue())
pack=struct.pack
def chunk(tag,data):return tag+pack('<I',len(data))+data+(b'\0' if len(data)%2 else b'')
def listchunk(tag,data):return chunk(b'LIST',tag+data)
mx=max(map(len,jpegs));n=len(jpegs)
avih=pack('<14I',round(1e6/fps),mx*fps,0,0x10,n,0,1,mx,W,H,0,0,0,0)
strh=pack('<4s4sIHH8I4h',b'vids',b'MJPG',0,0,0,0,1,fps,0,n,mx,0xffffffff,0,0,0,W,H)
strf=pack('<IiiHH4sIiiII',40,W,H,1,24,b'MJPG',W*H*3,0,0,0,0)
hdrl=listchunk(b'hdrl',chunk(b'avih',avih)+listchunk(b'strl',chunk(b'strh',strh)+chunk(b'strf',strf)))
idx=[];data=[];offset=4
for jpeg in jpegs:
 block=chunk(b'00dc',jpeg);idx.append(pack('<4sIII',b'00dc',0x10,offset,len(jpeg)));data.append(block);offset+=len(block)
body=b'AVI '+hdrl+listchunk(b'movi',b''.join(data))+chunk(b'idx1',b''.join(idx))
path=root/'Task_2_Motion_Demonstration.avi';path.write_bytes(b'RIFF'+pack('<I',len(body))+body)
# Validate RIFF container and all encoded JPEG frames.
assert path.stat().st_size==len(body)+8
for j in jpegs:Image.open(io.BytesIO(j)).verify()
print(f'AVI: {n} frames, {n/fps:.2f} s, {path.stat().st_size} bytes')
