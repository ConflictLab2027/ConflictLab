"""Exercise only the distribution built from this checkout in a new Windows Temp folder."""
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import tempfile
from zipfile import ZipFile

import pytest


@pytest.mark.skipif(os.name!="nt" or os.getenv("CONFLICTLAB_PACKAGE_TEST")!="1",reason="opt-in Windows package smoke")
def test_windows_package():
    from scripts.build_windows import NAME, ROOT, build
    raw=build()
    assert raw==build()
    saved=ROOT/"dist"/(NAME+".zip")
    if saved.exists():
        assert raw==saved.read_bytes()
    with tempfile.TemporaryDirectory(prefix="cl windows ") as directory:
        base=Path(directory).resolve()
        assert base.parent==Path(tempfile.gettempdir()).resolve()
        folder=base/NAME
        with ZipFile(BytesIO(raw)) as archive:
            for entry in archive.namelist():
                assert entry.startswith(NAME+"/") and (base/entry).resolve().is_relative_to(folder)
                assert not set(Path(entry).parts)&{".env","__pycache__",".git","workspaces","logs","data",".idea"}
                assert not entry.endswith((".db",".log",".pyc",".pem",".key"))
            archive.extractall(base)
        manifest=json.loads((folder/"package-manifest.json").read_bytes())
        assert all(sha256((folder/p).read_bytes()).hexdigest()==v for p,v in manifest.items())
        assert "frontend/assets/monaco/package/min/vs/loader.js" in manifest
        assert "research/results/m14-behavior.json" in manifest
        assert "scripts/windows.py" in manifest
        env={k:v for k,v in os.environ.items() if not k.upper().startswith(("CONFLICTLAB_","PYTHONPATH","PYTHONHOME"))}
        env.update(TEMP=str(base),TMP=str(base),PYTHONDONTWRITEBYTECODE="1")

        def run(script, arg):
            return subprocess.run(["cmd.exe","/d","/c",f"scripts\\{script}_Windows.bat",arg],cwd=folder,
                                  env=env,capture_output=True,text=True,timeout=120,stdin=subprocess.DEVNULL)

        print("Windows distribution",len(manifest),"files + manifest",len(raw),"bytes",sha256(raw).hexdigest())
        for script,arg in (("Setup","--verify"),("Start","--smoke"),("Demo","--smoke")):
            result=run(script,arg)
            print(script,result.stdout)
            assert result.returncode==0,result.stderr+result.stdout
            assert not list(base.glob("cl_demo_*"))
        assert not any((folder/d).exists() for d in ("data","workspaces","logs",".env"))
        (folder/"frontend/index.html").write_bytes(b"changed in private copy")
        rejected=run("Start","--check")
        assert rejected.returncode!=0 and "altered package" in rejected.stderr
