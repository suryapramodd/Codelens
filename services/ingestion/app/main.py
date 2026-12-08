import io, ipaddress, re, zipfile
from urllib.parse import urlparse
import httpx
from fastapi import FastAPI, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, HttpUrl

app = FastAPI(title="CodeLens Ingestion Service", version="1.0.0", description="Validates ZIP and public GitHub repository sources.")
MAX_ARCHIVE = 20 * 1024 * 1024
OWNER_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38}[A-Za-z0-9])?$")
REPO_RE = re.compile(r"^[A-Za-z0-9_.-]{1,100}$")

class GitHubRequest(BaseModel):
    url: str

@app.get("/health")
def health(): return {"status":"healthy","service":"ingestion"}

@app.get("/")
def root(): return {"service":"ingestion","version":"1.0.0","github_endpoint":"POST /github/archive"}

def parse_repo(raw: str):
    try: u=urlparse(raw.strip())
    except Exception: raise HTTPException(400,"Invalid GitHub URL.")
    if u.scheme != "https" or u.hostname not in ("github.com", "www.github.com") or u.port not in (None,443) or u.username or u.password:
        raise HTTPException(400,"Only public https://github.com/owner/repository URLs are supported.")
    parts=[x for x in u.path.split('/') if x]
    if len(parts) != 2 or not OWNER_RE.fullmatch(parts[0]) or not REPO_RE.fullmatch(parts[1].removesuffix('.git')):
        raise HTTPException(400,"Use a repository URL like https://github.com/owner/repository.")
    repo = parts[1].removesuffix('.git')
    if repo in ('.', '..'):
        raise HTTPException(400,"Invalid repository name.")
    return parts[0],repo

@app.post("/github/archive")
async def github_archive(req: GitHubRequest):
    owner,repo=parse_repo(req.url)
    api=f"https://api.github.com/repos/{owner}/{repo}/zipball"
    headers={"Accept":"application/vnd.github+json","User-Agent":"CodeLens-Project/2.0"}
    timeout=httpx.Timeout(35.0,connect=8.0)
    async with httpx.AsyncClient(timeout=timeout,follow_redirects=False) as client:
        try:
            first=await client.get(api,headers=headers)
            if first.status_code==404: raise HTTPException(404,"Repository not found or is private. Only public repositories are supported.")
            if first.status_code not in (200,301,302,303,307,308): raise HTTPException(502,f"GitHub returned HTTP {first.status_code}.")
            if first.status_code==200: data=first.content
            else:
                loc=first.headers.get('location','')
                parsed=urlparse(loc)
                if parsed.scheme!='https' or parsed.hostname not in ('codeload.github.com',): raise HTTPException(502,"GitHub returned an unexpected archive redirect.")
                second=await client.get(loc,headers={"User-Agent":"CodeLens-Project/2.0"})
                if second.status_code!=200: raise HTTPException(502,f"GitHub archive download failed with HTTP {second.status_code}.")
                data=second.content
        except httpx.HTTPError as exc: raise HTTPException(502,f"Could not reach GitHub: {str(exc)[:200]}")
    if len(data)>MAX_ARCHIVE: raise HTTPException(413,"GitHub archive exceeds the 20 MB limit.")
    if not data.startswith(b'PK\x03\x04'): raise HTTPException(502,"GitHub did not return a valid ZIP archive.")
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            infos=z.infolist()
            if len(infos)>1000: raise HTTPException(413,"Repository contains too many files (limit 1000).")
            total=0
            for info in infos:
                name=info.filename.replace('\\','/')
                if name.startswith('/') or '..' in name.split('/') or info.is_dir() and info.file_size:
                    raise HTTPException(400,"Repository archive contains an unsafe path.")
                total+=info.file_size
                if total>50*1024*1024: raise HTTPException(413,"Repository expands beyond the 50 MB limit.")
    except zipfile.BadZipFile: raise HTTPException(502,"GitHub archive is corrupt.")
    return Response(content=data,media_type='application/zip',headers={'Content-Disposition':f'attachment; filename="{owner}-{repo}.zip"','X-Project-Name':f'{owner}-{repo}'})
