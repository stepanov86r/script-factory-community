import json
import re
from collections import Counter
from pathlib import Path
from .common import duplicates,rel,text_file,walk




def inventory(files,root):
    ordered=sorted(files,key=lambda f:f.stat().st_size,reverse=True)
    return {'files':len(files),'bytes':sum(f.stat().st_size for f in files),
            'extensions':dict(Counter(f.suffix.lower() or '[без расширения]' for f in files)),
            'largest':[{'path':rel(f,root),'bytes':f.stat().st_size} for f in ordered[:20]]}

def rojo_projects(files):return [f for f in files if f.name.endswith('.project.json')]

def safe_reference(base, value, root):
    if not isinstance(value,str): return False
    candidate=Path(value)
    if candidate.is_absolute() or candidate.drive or candidate.root or '..' in candidate.parts: return False
    target=(base/candidate).absolute()
    if not target.is_relative_to(root): return False
    if any(p.is_symlink() or p.is_junction() for p in (target,*target.parents)): return False
    return target.resolve().is_relative_to(root.resolve()) and target.exists()

def rojo_paths(value,base,missing,root):
    if isinstance(value,dict):
        for k,v in value.items():
            if k=='$path' and isinstance(v,str):
                if not safe_reference(base,v,root):missing.append(v)
            elif isinstance(v,(dict,list)):rojo_paths(v,base,missing,root)
    elif isinstance(value,list):
        for v in value:rojo_paths(v,base,missing,root)

def run(ident,p,a):
    if not p.is_dir():raise ValueError('Нужен каталог проекта')
    files=walk(p)
    if ident.startswith('UN'):
        assets=p/'Assets';asset_files=[f for f in files if assets in f.parents]
        if ident=='UN01':return {'required':{n:(p/n).is_dir() for n in ['Assets','Packages','ProjectSettings']},'is_unity_project':all((p/n).is_dir() for n in ['Assets','Packages','ProjectSettings'])}
        if not assets.is_dir():raise ValueError('Assets не найден')
        if ident=='UN02':
            manifest=p/'Packages/manifest.json'
            if not manifest.is_file():raise ValueError('Packages/manifest.json не найден')
            deps=json.loads(text_file(manifest)).get('dependencies',{})
            if not isinstance(deps,dict):raise ValueError('Неверные dependencies')
            known=set()
            for f in files:
                if f.suffix=='.meta':
                    match=re.search(r'^guid:\s*([0-9a-f]{32})',text_file(f),re.M)
                    if match:known.add(match.group(1))
            references={}
            for f in asset_files:
                if f.suffix not in {'.unity','.prefab','.asset','.mat','.controller'}:continue
                if f.stat().st_size>2*1024*1024:continue
                try:s=text_file(f)
                except UnicodeError:continue
                for guid in re.findall(r'guid:\s*([0-9a-f]{32})',s):
                    if guid not in known and guid!='0'*32:references.setdefault(guid,[]).append(rel(f,p))
            # Missing GUIDs may belong to Packages or built-ins. Do not label all as proven missing.
            local_missing=[]
            for name,value in deps.items():
                if isinstance(value,str) and value.startswith('file:') and not safe_reference(manifest.parent,value[5:],p):local_missing.append(name)
            return {'packages':sorted(deps),'missing_local_packages':local_missing,'unresolved_guids':list(references.items())[:100],
                    'note':'GUID пакетов и встроенных ресурсов не разрешаются; это кандидаты для проверки, не доказанные ошибки'}
        if ident=='UN03':
            data=inventory(asset_files,p)
            data['missing_meta']=[rel(f,p) for f in asset_files if f.suffix!='.meta' and not Path(str(f)+'.meta').exists()][:100]
            return data
        if ident=='UN04':return duplicates([f for f in asset_files if f.suffix!='.meta'],p)
        if ident=='UN05':
            version=p/'ProjectSettings/ProjectVersion.txt'
            if not version.exists():raise ValueError('ProjectVersion.txt не найден')
            s=text_file(version);match=re.search(r'^m_EditorVersion:\s*(\S+)',s,re.M)
            names=['ProjectSettings.asset','EditorBuildSettings.asset','QualitySettings.asset']
            configs={n:(p/'ProjectSettings'/n).is_file() for n in names}
            return {'editor_version':match.group(1) if match else None,'config_files':configs,'packages_lock':(p/'Packages/packages-lock.json').is_file(),
                    'scope':'Наличие конфигураций; настройки Player не изменяются'}
    projects=rojo_projects(files)
    code=[f for f in files if f.suffix.lower() in {'.lua','.luau'}]
    if ident=='RB01':return {'rojo_projects':[rel(f,p) for f in projects],'code_files':len(code),'studio_files':[rel(f,p) for f in files if f.suffix.lower() in {'.rbxl','.rbxlx','.rbxm','.rbxmx'}][:50]}
    if ident=='RB02':
        missing=[]
        for f in projects:
            obj=json.loads(text_file(f));rojo_paths(obj,f.parent,missing,p)
        return {'missing_paths':missing[:100],'project_count':len(projects),'manifests':[rel(f,p) for f in files if f.name in {'wally.toml','wally.lock','aftman.toml','rokit.toml','pesde.toml'}],
                'scope':'Локальные пути Rojo; сетевые пакеты не скачиваются и не проверяются'}
    if ident=='RB03':return inventory(files,p)
    if ident=='RB04':return duplicates([f for f in files if f.suffix.lower() in {'.lua','.luau','.rbxm','.rbxmx','.png','.jpg','.wav','.mp3','.json'}],p)
    if ident=='RB05':
        reports=[]
        for f in projects:
            obj=json.loads(text_file(f))
            reports.append({'path':rel(f,p),'has_name':isinstance(obj.get('name'),str),'valid_tree':isinstance(obj.get('tree'),dict)})
        return {'projects':reports,'tool_configs':{n:(p/n).exists() for n in ['selene.toml','stylua.toml','.luaurc','wally.toml','rokit.toml']}}
    raise ValueError('Unknown game tool')
