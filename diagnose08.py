"""Offline diagnostic only. Search all supported drop positions in fixed order."""
from reserve import fresh
from online import W,D,H,candidates,verify,limit
from collections import Counter
import json

def diagnose(items):
    if sum(a*b*h for a,b,h,m in items)>W*D*H:
        return 'volume',()
    dead=set()
    def search(s,top):
        if len(s)==len(items): return s
        key=len(s),top
        if key in dead:return
        for p,r in sorted(candidates(s,items[len(s)]),key=lambda t:(-t[1],t[0][2])):
            x,y,z,a,b,h,m=p
            heights=list(top)
            for i in range(x,x+a):
                for j in range(y,y+b): heights[i*D+j]=z+h
            result=search(s+(p,),tuple(heights))
            if result:return result
        # Only geometry depends solely on the skyline. Never cache LP failures.
        dead.add(key)
    s=search((),(0,)*(W*D))
    if not s:return 'no_supported_path',()
    verify(s,items)
    for k in range(1,len(s)+1):
        try:limit(s[:k],0,8)
        except ValueError as e:
            if str(e)!='No equilibrium at rest':raise
            return 'unresolved',s
    return 'witness',s

if __name__=='__main__':
    with open('test071/stdout.txt') as f:
        rows={r['case']:r for r in map(json.loads,f)}
    counts=Counter()
    for i,items in fresh():
        if rows[i]['counts'][-1]==len(items):continue
        tag,s=diagnose(items)
        counts[tag]+=1
        print(json.dumps(dict(case=i,status=tag,path=s)),flush=True)
    assert sum(counts.values())==73
    import sys
    print(counts,file=sys.stderr)
