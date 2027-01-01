import hashlib
import json
import os
import re
from collections import defaultdict
from pathlib import Path

SKIP = {'.git','.venv','venv','node_modules','Library','Temp','obj','__pycache__','.cache','dist','build','.superpowers','state','reports','.codex','.ssh'}
TEXT = {'.md','.txt','.json','.toml','.yaml','.yml','.py','.ps1','.js','.ts','.cs','.lua','.luau','.xml','.csv','.log','.jsonl','.unity','.prefab','.asset','.meta'}
SECRET_NAMES = {'auth.json','credentials.json','.env','.env.local','api-token.txt','id_rsa','id_ed25519'}
MAX_FILES=20000
MAX_TEXT=2*1024*1024

def secret(path):
    n=Path(path).name.casefold()
    return n in SECRET_NAMES or n.startswith('.env.') or any(s in n for s in ('private-key','api-key','api_key','password','credential','secret','keystore')) or Path(path).suffix.casefold() in {'.pem','.key','.pfx','.p12'}

def path_input(value):
    if not value: raise ValueError('Нужен --path')
    p=Path(value).absolute()
    if p.anchor.startswith(('\\\\','//')): raise ValueError('Local paths only')
    if any(x.is_symlink() or x.is_junction() for x in [p,*p.parents]): raise ValueError('Символические ссылки и junction не поддерживаются')
    if not p.exists(): raise ValueError('Входной путь не существует')
    if secret(p): raise ValueError('Чтение файлов секретов запрещено')
    return p

def scan_error(exc):
    raise exc

def walk(p):
    if p.is_file(): return [p]
    result=[]
    for folder,dirs,files in os.walk(p,followlinks=False,onerror=scan_error):
        dirs[:] = sorted(d for d in dirs if d.casefold() not in {x.casefold() for x in SKIP} and not secret(Path(folder)/d) and not (Path(folder)/d).is_symlink() and not (Path(folder)/d).is_junction())
        for name in sorted(files):
            f=Path(folder)/name
            if f.is_symlink() or f.is_junction() or secret(f): continue
            result.append(f)
            if len(result)>MAX_FILES: raise ValueError(f'Более {MAX_FILES} файлов: выберите более узкий каталог')
    return result

def text_file(p):
    p=path_input(p)
    if secret(p): raise ValueError('Файл секретов исключён')
    if p.stat().st_size>MAX_TEXT: raise ValueError('Текстовый файл больше 2 MiB: выберите меньший файл')
    return p.read_text(encoding='utf-8-sig',errors='strict')

def rel(p,root):
    return str(p.relative_to(root)) if root.is_dir() else p.name

def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''): h.update(block)
    return h.hexdigest()

def duplicates(files,root):
    by_size=defaultdict(list)
    for f in files: by_size[f.stat().st_size].append(f)
    by_hash=defaultdict(list)
    for group in by_size.values():
        if len(group)>1:
            for f in group: by_hash[digest(f)].append(rel(f,root))
    groups=[v for v in by_hash.values() if len(v)>1]
    return {'duplicate_groups':len(groups),'groups':groups[:100],'truncated':len(groups)>100}

def output_path(value,source):
    if not value: raise ValueError('Нужен --output для нового файла')
    out=Path(value).absolute()
    if out.anchor.startswith(('\\\\','//')): raise ValueError('Local paths only')
    if out.exists() or out.is_symlink(): raise ValueError('Выходной файл уже существует; перезапись запрещена')
    if not out.parent.is_dir(): raise ValueError('Каталог --output должен существовать')
    if out.resolve()==source.resolve(): raise ValueError('Нельзя перезаписывать входной файл')
    for parent in [out.parent,*out.parents]:
        if parent.is_symlink() or parent.is_junction(): raise ValueError('Выход через ссылку запрещён')
    return out

def write_bytes(out,data):
    with out.open('xb') as f: f.write(data)

def json_bytes(value):
    return (json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode('utf-8')
