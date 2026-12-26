"""Sample the deformed Group 3 meshes, including soles, jaw and tail.
Run python rigging/check_group3.py from the project root. Requires NumPy.
This checks the meshes exported by body.py, which use tightly packed accessors.
"""
from pathlib import Path
import json
import struct
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pose import Rig, UP, turn


def read_skin(name):
    raw = (ROOT / 'test_models' / (name+'.glb')).read_bytes()
    size = struct.unpack_from('<I', raw, 12)[0]
    doc = json.loads(raw[20:20+size])
    def read(i):
        a = doc['accessors'][i]
        view = doc['bufferViews'][a['bufferView']]
        offset = size + 28 + view['byteOffset']
        dtype = {5121:'u1', 5126:'<f4'}[a['componentType']]
        return np.frombuffer(raw[offset:offset+view['byteLength']],dtype).reshape(a['count'],-1)
    keys = [doc['nodes'][j]['name'] for j in doc['skins'][0]['joints']]
    attrs = [mesh['attributes'] for mesh in doc['meshes'][0]['primitives']]
    p, j, w = (np.vstack([read(part[k]) for part in attrs])
               for k in ('POSITION','JOINTS_0','WEIGHTS_0'))
    assert j.max()<len(keys) and np.isfinite(p).all()
    assert np.allclose(w.sum(axis=1),1,atol=1e-5) and w.min()>=0
    return keys, np.column_stack((p,np.ones(len(p)))), j, w


def sample(rig, keys, clip, time):
    def value(track):
        t,x,y,z = np.asarray(track).T
        return np.array([np.interp(time,t,col) for col in (x,y,z)])
    pos,rot = {},{}
    matrices = []
    for bone in keys:
        parent = UP.get(bone)
        rest = rig.rest[bone]
        local = turn(value(clip['bones'].get(bone,[[0,0,0,0]])))
        if parent:
            rot[bone] = rot[parent] @ local
            pos[bone] = pos[parent] + rot[parent] @ (rest - rig.rest[parent])
        else:
            rot[bone] = local
            pos[bone] = rest + rig.high*value(clip.get('move',[[0,0,0,0]]))
        matrices.append(np.column_stack((rot[bone],pos[bone]-rot[bone]@rest)))
    return np.array(matrices)


def check(name):
    rig = Rig(name,name)
    keys,p,j,w = read_skin(name)
    for action in ('idle','walk','run','eat','sleep','special'):
        clip = json.loads((ROOT/'animals'/name/(action+'.json')).read_text())
        floor = []
        for t in np.linspace(0,clip['seconds'],48,endpoint=False):
            m = sample(rig, keys, clip, t)
            # Multiply just the vertical component of the skinning matrices.
            heights = np.einsum('nki,ni,nk->n',m[:,1,:][j],p,w)
            assert np.isfinite(heights).all()
            floor.append(heights.min()/rig.high)
        # Small excursions are expected at toe roll. Catch deep floor crossings.
        print(f'{name} {action} minimum height in body units {min(floor):.4f}')
        if min(floor)<-.02:
            raise ValueError(f'{name} {action} passes through the ground')


if __name__ == '__main__':
    for animal in sys.argv[1:] or ['giraffe','hippo','camel','monkey','fennec']:
        check(animal)
