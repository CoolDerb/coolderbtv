from coolderbtv.providers.m3u import parse_m3u
def test_parser():
    text='#EXTM3U\n#EXTINF:-1 tvg-id="ABC.us",ABC News\nhttps://example.com/abc.m3u8\n'
    ch=parse_m3u(text,'test'); assert len(ch)==1 and ch[0].name=='ABC News'
