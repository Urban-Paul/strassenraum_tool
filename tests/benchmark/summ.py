import json,collections,sys
r=json.load(open(sys.argv[1]))
g=collections.defaultdict(list);k2=collections.defaultdict(list)
for x in r:
    s=x['plan'].rsplit('_',1)[0]; g[s].append(float(x['crown_iou']))
for k,v in g.items(): print(k,round(sum(v)/len(v),2),[round(a,2) for a in v])
