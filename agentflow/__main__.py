import argparse
import sys
from .core import (STAGES, ValidationError, build_manifest, validate_manifest,
                   gate, verify_transition, read_manifest, write_manifest)

def main(argv=None):
    p = argparse.ArgumentParser(prog='agentflow', description='Local-first AI handoff validation')
    sub = p.add_subparsers(dest='command', required=True)
    make = sub.add_parser('create', help='Create a new manifest without overwriting an existing file')
    for field in ('root', 'run-id', 'agent', 'output'):
        make.add_argument('--' + field, required=True)
    make.add_argument('--stage', choices=STAGES, required=True)
    make.add_argument('--artifact', action='append', required=True)
    make.add_argument('--check', action='append', required=True, metavar='NAME=STATUS')
    make.add_argument('--notes', default='')
    for cmd in ('verify', 'gate', 'transition'):
        q = sub.add_parser(cmd)
        q.add_argument('--root', required=True)
        q.add_argument('manifest')
        if cmd == 'gate':
            q.add_argument('--require', action='append', default=[])
        if cmd == 'transition':
            q.add_argument('next_manifest')
    args = p.parse_args(argv)
    try:
        if args.command == 'create':
            checks = {}
            for item in args.check:
                key, sep, status = item.partition('=')
                if not sep or key in checks:
                    raise ValidationError('checks must be unique NAME=STATUS pairs')
                checks[key] = status
            m = build_manifest(args.root, args.run_id, args.agent, args.stage,
                               args.artifact, checks, args.notes)
            write_manifest(args.output, m)
        else:
            m = read_manifest(args.manifest)
            if args.command == 'verify':
                validate_manifest(m, args.root)
            elif args.command == 'gate':
                gate(m, args.root, args.require)
            else:
                verify_transition(m, read_manifest(args.next_manifest), args.root)
        print(f'OK: {args.command}')
        return 0
    except (OSError, ValueError, UnicodeError) as e:
        print(f'ERROR: {e}', file=sys.stderr)
        return 1

if __name__ == '__main__':
    sys.exit(main())
