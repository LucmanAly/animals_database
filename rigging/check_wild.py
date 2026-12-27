"""Run from the repository root with Python 3 and NumPy. Checks groups 5–12."""
import json
from pathlib import Path
import struct

import numpy as np


def read_mesh(path):
    data = Path(path).read_bytes()
    magic, version, total, n, tag = struct.unpack_from('<4sIII4s', data)
    assert magic == b'glTF' and version == 2 and total == len(data) and tag == b'JSON'
    model = json.loads(data[20:20+n])
    raw = memoryview(data)[28+n:]

    def array(i):
        a = model['accessors'][i]
        v = model['bufferViews'][a['bufferView']]
        dtype = {5126: '<f4', 5121: 'u1', 5125: '<u4'}[a['componentType']]
        count = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4, MAT4=16)[a['type']]
        return np.frombuffer(raw, dtype, a['count']*count,
                             v.get('byteOffset', 0)+a.get('byteOffset', 0)).reshape(-1, count)

    mesh = model['meshes'][0]['primitives'][0]
    attrs = {k: array(i) for k, i in mesh['attributes'].items()}
    p = attrs['POSITION']
    assert all(len(a) == len(p) and np.isfinite(a).all() for a in attrs.values())
    assert array(mesh['indices']).max() < len(p)
    skin = model['skins'][0]
    joints = skin['joints']
    assert attrs['JOINTS_0'].max() < len(joints)
    w = attrs['WEIGHTS_0']
    assert w.min() >= 0 and np.allclose(w.sum(1), 1, atol=1e-5)
    positions = {}
    inv = array(skin['inverseBindMatrices']).reshape(-1, 4, 4)
    for i, index in enumerate(joints):
        node = model['nodes'][index]
        parent = next((j for j in joints if index in model['nodes'][j].get('children', [])), None)
        positions[index] = positions.get(parent, np.zeros(3)) + node['translation']
        assert np.allclose(positions[index], -inv[i, 3, :3], atol=1e-5)
    return {model['nodes'][i]['name'] for i in joints}


def validate(row):
    name = row['id']
    model = row['model_credit']
    assert model['public_ok'] and row['model'] == model['file']
    names = read_mesh(row['model'])
    mapping = json.loads(Path(model['map']).read_text())
    assert names == set(mapping.values())
    expected = {'idle', 'special'}
    if row['group'] < 9 or row['group']==12:
        expected.update(('walk', 'run', 'eat', 'sleep'))
    assert set(row['motions']) == expected
    seen = set()
    for action, slot in row['motions'].items():
        clip = json.loads(Path(slot['file']).read_text())
        assert (clip['animal'], clip['action']) == (name, action)
        assert set(clip['bones']) == set(mapping)
        assert slot['seconds'] == clip['seconds'] > 0
        changing = False
        for track in [clip['move'], *clip['bones'].values()]:
            t = np.array(track)
            assert np.isfinite(t).all() and np.all(np.diff(t[:, 0]) > 0)
            assert t[0, 0] == 0 and t[-1, 0] == clip['seconds']
            assert np.allclose(t[0, 1:], t[-1, 1:])
            changing |= np.ptp(t[:, 1:], axis=0).max() > 0
        signature = json.dumps([clip['move'], clip['bones']], sort_keys=True)
        assert changing and signature not in seen, (name, action)
        seen.add(signature)
    for slot in row['sounds'].values():
        if slot['status'] == 'missing':
            assert slot.get('note')
        else:
            assert slot['public_ok'] and Path(slot['file']).stat().st_size > 0


if __name__ == '__main__':
    rows = [a for a in json.loads(Path('catalog.json').read_text())['animals'] if 5 <= a['group'] <= 12]
    for animal in rows:
        try:
            validate(animal)
        except Exception as exc:
            raise ValueError(animal['id']) from exc
    assert len(set(a['id'] for a in rows)) == len(rows) == 31 + sum(r["group"]==12 for r in rows)
    print('Checked', len(rows), 'models and', sum(len(a['motions']) for a in rows), 'motion clips.')
