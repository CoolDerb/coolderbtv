from pathlib import Path
BASE={"Government":50,"News":200,"Sports":300,"Entertainment":400,"Classic TV":500,"Movies":600,"Kids":700,"Music":800,"Science":900,"Adult":6000}
def assign_numbers(chs):
    counters=dict(BASE); used=set()
    for c in chs:
        n=counters.get(c.category,400)
        while n in used:n+=1
        c.number=n; used.add(n); counters[c.category]=n+1
def extinf(c):
    attrs=[
        f'tvg-name="{c.name}"',
        f'tvg-chno="{c.number}"',
        f'channel-number="{c.number}"',
        f'group-title="{c.category}"',
        f'coolderb-provider="{c.provider}"',
    ]
    if c.tvg_id:
        attrs.insert(0, f'tvg-id="{c.tvg_id}"')
    if c.tvg_logo:
        attrs.append(f'tvg-logo="{c.tvg_logo}"')
    return f'#EXTINF:-1 {" ".join(attrs)},{c.name}'
def write_playlist(path,chs,title):
    lines=["#EXTM3U",f"# {title} - {len(chs)} channels"]
    for c in chs:lines.extend([extinf(c),c.url])
    path.write_text("\n".join(lines)+"\n")
def split_playlist(chs,out,size=500):
    for p in out.glob("CoolDerb_Master_Part*.m3u"):p.unlink()
    paths=[]
    for i,start in enumerate(range(0,len(chs),size),1):
        p=out/f"CoolDerb_Master_Part{i}.m3u"; write_playlist(p,chs[start:start+size],f"CoolDerbTV Master Part {i}"); paths.append(p)
    return paths
