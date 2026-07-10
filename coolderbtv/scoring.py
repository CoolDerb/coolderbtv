from coolderbtv.utils.names import simplify_name
def score(c,favs):
    s=50; t=f"{c.name} {c.url}".lower()
    if c.tvg_id:s+=12
    if c.tvg_logo:s+=6
    if ".m3u8" in c.url:s+=8
    if "1080" in t:s+=8
    if simplify_name(c.name) in {simplify_name(x) for x in favs}:s+=35
    if c.url.startswith("https://"):s+=3
    return s
