from coolderbtv.models import Channel
from coolderbtv.playlists import split_playlist
def test_splitter(tmp_path):
    ch=[Channel(str(i),f"https://example.com/{i}.m3u8","test",number=i) for i in range(1200)]
    parts=split_playlist(ch,tmp_path,500)
    assert len(parts)==3
