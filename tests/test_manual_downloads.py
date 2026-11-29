"""Verify binary manual embedding, HTTP downloads and unchanged archive shape."""
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
import io
from pathlib import Path
import sys
import tempfile
import threading
from unittest.mock import patch
import zipfile
import status
import appliance

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from manual_files import FILES, encode_documents
from build_compat import build, helper
from package_release import package
from check_manual_bundle import verify
from build_manual import build_manual

# Minimal synthetic assets: not real manuals; no privileged operations.
pdf = b'%PDF-1.7\n%%EOF\n'
buffer = io.BytesIO()
with zipfile.ZipFile(buffer, 'w') as archive:
    archive.writestr('mimetype', 'application/epub+zip')
samples = dict(zip(FILES, (pdf, buffer.getvalue())))
with tempfile.TemporaryDirectory() as temp:
    root = Path(temp)
    documents = root/'manuals'
    documents.mkdir()
    for name, data in samples.items():
        (documents/name).write_bytes(data)
    encoded = encode_documents(documents)
    bundle=root/'bundle'
    build(bundle, documents)
    package(bundle, root/'bundle.tar.gz')
    verify(root/'bundle.tar.gz', documents)
    dest=root/'extracted';dest.mkdir()
    appliance.extract(root/'bundle.tar.gz', dest)
    assert set(p.relative_to(dest).as_posix() for p in dest.rglob('*') if p.is_file()) == appliance.REQUIRED
    with patch.object(status, 'MANUAL_DOWNLOADS', encoded), patch.object(status, 'MANUAL_ASSETS', build_manual(downloads=True)):
        server=ThreadingHTTPServer(('127.0.0.1',0), status.Handler)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            for name,data in samples.items():
                conn=HTTPConnection('127.0.0.1',server.server_port,timeout=3)
                conn.request('GET','/manual/'+name)
                response=conn.getresponse()
                assert response.status == 200
                assert response.getheader('Content-Type') == FILES[name]
                assert response.getheader('Content-Disposition') == 'attachment; filename="'+name+'"'
                assert response.read() == data
                conn.close()
            assert all('/manual/'+name in status.MANUAL_ASSETS['/manual/'][1] for name in FILES)
        finally:
            server.shutdown();server.server_close();thread.join()
print('PASS: version-bundled binary manual downloads and compatible release archive')
