"""Size of every model, straight from the files.  python3 test/sizes.py [folder]"""
import json, struct, sys, glob, os
def load(p):
    d = open(p, 'rb').read(); n = struct.unpack('<I', d[12:16])[0]; return json.loads(d[20:20+n])
def rot(q, v):
    x,y,z,w=q; u=(x,y,z); c=lambda a,b:(a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
    t=c(u,v); t=tuple(2*i for i in t); s=c(u,t); return tuple(v[i]+w*t[i]+s[i] for i in range(3))
for p in sorted(glob.glob(f'assets/models/{sys.argv[1] if len(sys.argv)>1 else "props"}/*.glb')):
    j=load(p); lo=[9e9]*3; hi=[-9e9]*3; tris=0; parts=[]
    def walk(i, tf):
        global tris
        n=j['nodes'][i]; t=n.get('translation',[0,0,0]); q=n.get('rotation',[0,0,0,1]); s=n.get('scale',[1,1,1])
        f=lambda v: tf(tuple(a+b for a,b in zip(rot(q,tuple(v[k]*s[k] for k in range(3))),t)))
        parts.append(n.get('name'))
        if 'mesh' in n:
            for pr in j['meshes'][n['mesh']]['primitives']:
                a=j['accessors'][pr['attributes']['POSITION']]; tris+=j['accessors'][pr['indices']]['count']//3
                for x in (a['min'][0],a['max'][0]):
                    for y in (a['min'][1],a['max'][1]):
                        for z in (a['min'][2],a['max'][2]):
                            w=f((x,y,z))
                            for k in range(3): lo[k]=min(lo[k],w[k]); hi[k]=max(hi[k],w[k])
        for c in n.get('children',[]): walk(c,f)
    for r in j['scenes'][0]['nodes']: walk(r,lambda v:v)
    print('%-22s w%.2f h%.2f d%.2f  x[%.2f %.2f] y[%.2f %.2f] z[%.2f %.2f] %5d tri %d parts %s'%(os.path.basename(p)[:-4],hi[0]-lo[0],hi[1]-lo[1],hi[2]-lo[2],lo[0],hi[0],lo[1],hi[1],lo[2],hi[2],tris,len(parts),' '.join(x or '?' for x in parts[1:]) if len(parts)>1 else ''))
