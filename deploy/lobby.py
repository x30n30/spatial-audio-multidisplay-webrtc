"""Generate only the local meeting lobby links. The study commit stays intact."""
from pathlib import Path
import sys
page=Path(sys.argv[1])
s=page.read_text()
anchor='<h1>SPATIAL AUDIO CONFERENCE</h1>'
assert s.count(anchor)==1
page.write_text(s.replace(anchor,anchor+'''
      <nav aria-label="Project" style="display:flex;flex-wrap:wrap;justify-content:center;gap:12px;font:14px system-ui">
        <a style="color:#76e2c6" href="/experiment/?src=demo">Listen to demo</a>
        <a style="color:#adcef9" href="/experiment/">Study information</a>
        <a style="color:#adcef9" href="https://github.com/x30n30/spatial-audio-multidisplay-webrtc/tree/a94d0e5f2bbcb3678236ae2743708cd23857be8f">Source</a>
      </nav>''').replace('#lobby {','#lobby { overflow:auto;').replace('.lobby-card {','.lobby-card { margin:auto;'))
