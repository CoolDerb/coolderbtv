from dataclasses import dataclass
@dataclass
class Channel:
    name:str
    url:str
    provider:str
    tvg_id:str=""
    tvg_logo:str=""
    group:str=""
    category:str="Entertainment"
    number:int=0
    score:int=50
    adult:bool=False
    logical_key:str=""
