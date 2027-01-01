import argparse
import json
import sys
from factory.runner import execute, COMMANDS

def main():
    if hasattr(sys.stdout,'reconfigure'): sys.stdout.reconfigure(encoding='utf-8')
    parser=argparse.ArgumentParser(description='Script Factory Community (offline)')
    sub=parser.add_subparsers(dest='command',required=True)
    sub.add_parser('list')
    run=sub.add_parser('run')
    run.add_argument('id',choices=COMMANDS)
    run.add_argument('--path',required=True)
    run.add_argument('--output')
    run.add_argument('--inputs',nargs='+')
    run.add_argument('--encoding',default='utf-8-sig')
    run.add_argument('--delimiter')
    run.add_argument('--column')
    run.add_argument('--value')
    run.add_argument('--decimal-separator',default='.')
    mode=run.add_mutually_exclusive_group()
    mode.add_argument('--apply',action='store_true')
    mode.add_argument('--dry-run',action='store_true')
    a=vars(parser.parse_args())
    result=({'ok':True,'tools':COMMANDS} if a['command']=='list' else execute(a['id'],{k:v for k,v in a.items() if v is not None}))
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return 0 if result['ok'] else 1

if __name__=='__main__': raise SystemExit(main())
