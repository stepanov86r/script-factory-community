from pathlib import Path
from .common import path_input, output_path, write_bytes, secret
from . import business_tools, game_tools

COMMANDS = {
 'BZ01':'Validate CSV', 'BZ02':'Merge CSV', 'BZ03':'Deduplicate CSV',
 'BZ04':'Filter CSV','BZ05':'Exact decimal summary','BZ06':'CSV to JSON',
 'UN01':'Unity structure','UN02':'Unity dependency candidates','UN03':'Unity asset inventory',
 'UN04':'Unity duplicate assets','UN05':'Unity configuration inventory',
 'RB01':'Roblox and Rojo structure','RB02':'Rojo local paths','RB03':'Roblox asset inventory',
 'RB04':'Roblox duplicate assets','RB05':'Roblox config inventory',
}
WRITERS = {'BZ02','BZ03','BZ04','BZ06'}

def execute(ident,args,record=False):
    dry = not (args.get('apply') and not args.get('dry_run'))
    try:
        if ident not in COMMANDS: raise ValueError('Unknown community tool')
        p=path_input(args.get('path'))
        if ident.startswith('BZ'):
            data,payload=business_tools.run(ident,p,args)
            if ident in WRITERS:
                out=output_path(args.get('output'),p)
                if secret(out): raise ValueError('Secret-name output is not supported')
                if not dry: write_bytes(out,payload)
        else:
            if args.get('apply') or args.get('output'): raise ValueError('Game checks are read-only')
            data=game_tools.run(ident,p,args)
        return {'ok':True,'tool_id':ident,'dry_run':dry if ident in WRITERS else True,'data':data}
    except (ValueError,OSError,UnicodeError,TypeError) as e:
        # Do not echo OS exceptions, input text or absolute paths.
        return {'ok':False,'tool_id':ident,'dry_run':dry,'error':str(e) if isinstance(e,ValueError) and not isinstance(e,UnicodeError) else 'Invalid or inaccessible input'}
