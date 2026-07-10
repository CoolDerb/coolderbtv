import re, urllib.request
from coolderbtv.models import Channel
def fetch_url(url,timeout=30):
    req=urllib.request.Request(url,headers={"User-Agent":"CoolDerbTV/0.9 VLC/3.0"})
    with urllib.request.urlopen(req,timeout=timeout) as r: return r.read().decode("utf-8",errors="ignore")
def attr(s,k):
    m=re.search(rf'{re.escape(k)}="([^"]*)"',s); return m.group(1).strip() if m else ""
def parse_m3u(text,provider):
    lines=[x.strip() for x in text.splitlines()]; out=[]; i=0
    while i<len(lines):
        if not lines[i].startswith("#EXTINF"): i+=1; continue
        info=lines[i]; name=info.split(",",1)[-1].strip() if "," in info else "Unknown"; j=i+1; url=""
        while j<len(lines):
            if lines[j] and not lines[j].startswith("#"): url=lines[j]; break
            j+=1
        if url.startswith(("http://","https://")):
            out.append(Channel(name,url,provider,attr(info,"tvg-id"),attr(info,"tvg-logo"),attr(info,"group-title")))
        i=j+1
    return out
