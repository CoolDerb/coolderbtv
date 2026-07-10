from coolderbtv.utils.names import logical_key
RELIGION=["god","jesus","christian","church","bible","gospel","faith","tbn","daystar","ewtn","ministry","worship"]
SHOPPING=["qvc","hsn","shopping","shoplc","jewelry","jtv","infomercial"]
FOREIGN=["arabic","armenian","bengali","chinese","filipino","french","german","greek","hindi","italian","japanese","korean","polish","portuguese","russian","spanish","thai","turkish","urdu","vietnamese","latino","espanol"]
ADULT=["adult","xxx","18+","after dark","playboy","penthouse","hustler","erotic"]
RULES=[("Government",["government","council","legislature","senate","county","city","township","municipal","public access","c-span","school board"]),("Adult",ADULT),("News",["news","cnn","weather","bloomberg","reuters","livenow"]),("Sports",["sports","stadium","nfl","nba","mlb","nhl","soccer","fifa","golf","nascar"]),("Classic TV",["classic tv","retro tv","metv","antenna tv","rewind tv","bonanza","gunsmoke","perry mason"]),("Movies",["movie","movies","cinema","film","filmrise","cinevault"]),("Kids",["kids","pbs kids","cartoon","toon","lego","happykids"]),("Music",["music","vevo","stingray","concert"]),("Science",["nasa","science","documentary","nature","space","smithsonian"])]
def has_any(t,ws): return any(w in t.lower() for w in ws)
def classify(c):
    t=f"{c.name} {c.group} {c.tvg_id}".lower(); c.category="Entertainment"
    for cat,ws in RULES:
        if has_any(t,ws): c.category=cat; break
    c.adult=c.category=="Adult" or has_any(t,ADULT); c.logical_key=logical_key(c)
def removal_reason(c,cfg):
    f=cfg.get("filters",{}); t=f"{c.name} {c.group} {c.tvg_id}".lower()
    if f.get("keep_government",True) and c.category=="Government": return ""
    if f.get("keep_adult",True) and c.adult: return ""
    if f.get("remove_religion",True) and has_any(t,RELIGION): return "religion"
    if f.get("remove_shopping",True) and has_any(t,SHOPPING): return "shopping"
    if f.get("remove_foreign",True) and has_any(t,FOREIGN): return "foreign"
    return ""
