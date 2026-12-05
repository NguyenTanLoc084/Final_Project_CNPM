"""Điểm khởi chạy máy chủ ARENA và điều phối các lệnh CLI."""

import argparse
import sys
from app import create_app
from app.cli import run_backup, run_init_admin, run_seed_demo


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] in ("init-admin", "backup", "init-demo"):
        cmd = argv[0]
        app = create_app()
        if cmd == "init-admin":
            run_init_admin(app)
        elif cmd == "init-demo":
            run_seed_demo(app)
        elif cmd == "backup":
            if len(argv) < 2:
                raise SystemExit("Cách dùng: python run.py backup <duong_dan_tep>")
            run_backup(app, argv[1])
        return

    parser = argparse.ArgumentParser(description="ARENA - Quản lý giải đấu Liên Quân")
    parser.add_argument("--demo", action="store_true", help="Nạp dữ liệu demo nếu CSDL trống")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=5000)
    parser.add_argument("--init-admin", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--init-demo", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--backup", metavar="FILE", help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    app = create_app()

    if args.init_admin:
        run_init_admin(app)
        raise SystemExit
    if args.backup:
        run_backup(app, args.backup)
        raise SystemExit
    if args.demo or args.init_demo:
        run_seed_demo(app)
        if args.init_demo:
            raise SystemExit

    print(f"ARENA: http://{args.host}:{args.port} | Dừng bằng Ctrl+C")
    app.run(host=args.host, port=args.port, debug=False, threaded=True)


if __name__ == "__main__":
    main()
