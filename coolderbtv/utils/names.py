import re
NOISE={"us","usa","hd","fhd","uhd","4k","sd","east","west","feed","stream","official","live","television","channel","network","free","fast"}
ALIASES={"cbsn":"cbs news","cbs news 24 7":"cbs news","live now from fox":"livenow fox","me tv":"metv","nasa public":"nasa tv"}
def simplify_name(v):
    v=re.sub(r"[^a-z0-9]+"," ",v.lower().replace("&"," and "))
    return " ".join(x for x in v.split() if x not in NOISE)
def logical_key(c):
    s=c.tvg_id.replace(".us","") if c.tvg_id else c.name
    k=simplify_name(s); return ALIASES.get(k,k)
