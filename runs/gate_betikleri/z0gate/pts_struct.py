import json, sys, collections
p = sys.argv[1]
sa = sys.argv[2]
d = json.load(open(p, encoding='utf-8'))
split = {g['group_id']: g['split'] for g in json.load(open(sa, encoding='utf-8'))}
print('top type', type(d).__name__)
if isinstance(d, dict):
    print('top keys', list(d.keys())[:20])
    items = None
    for k,v in d.items():
        if isinstance(v, list):
            print('list key', k, len(v))
            items = v
else:
    items = d
print('n items', len(items))
# find first train item
def gid(it):
    for k in ('group_id','gid','group'):
        if k in it: return it[k]
    return None
first = None
for it in items:
    g = gid(it)
    if g is not None and split.get(g) == 'train':
        first = it; break
print('keys of first train item:')
def show(o, ind=0):
    for k,v in o.items():
        if isinstance(v, dict):
            print(' '*ind + k, '{dict}')
            show(v, ind+2)
        elif isinstance(v, list):
            print(' '*ind + k, 'list', len(v), (repr(v[:3])[:120] if len(v) else ''))
        else:
            print(' '*ind + k, '=', repr(v)[:120])
show(first)
# count kinds per split (counts only)
c = collections.Counter()
for it in items:
    g = gid(it)
    c[(split.get(g), it.get('kind', it.get('event_type', it.get('role','?'))))] += 1
for k in sorted(c, key=str): print(k, c[k])
