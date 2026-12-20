"""Run from release root. Verify study URLs, including old browser requests."""
import importlib.util, threading, urllib.request, tempfile
from pathlib import Path
src=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('study',src/'server.py')
study=importlib.util.module_from_spec(spec)
spec.loader.exec_module(study)
study.check_speech()
with study.HTTPServer(('127.0.0.1',0),study.ExperimentHandler) as server:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    def get(path):
        with urllib.request.urlopen(f'http://127.0.0.1:{server.server_port}/assets/{path}',timeout=5) as r:
            return r.read()
    files=list((src/'app/assets/speech').glob('*.wav'))
    assert len(files)==22
    for f in files:
        assert get('audio/'+f.name)==get('speech/'+f.name)==f.read_bytes()
    for channel in ['left','right']:
        path='audio/headphone_check_'+channel+'.wav'
        assert get(path)==(src/'app/assets'/path).read_bytes()
    server.shutdown()
print('PASS: 22 speech pairs and both headphone tones')
