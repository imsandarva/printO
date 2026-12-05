"""Start printO. This only wires the pieces and runs them."""

import sys

from printo.config import load_settings
from printo.doctor import main as doctor_main
from printo.runtime import boot, report
from printo.serve import serve


def main(argv: list[str] | None = None) -> None:
    args = list(sys.argv[1:] if argv is None else argv)
    if args == ["doctor"]:
        raise SystemExit(doctor_main())
    settings = load_settings(args)
    ctx = boot(settings)
    if settings.check_only:
        try:
            report(ctx)
        finally:
            ctx.db.close()
        return
    serve(ctx)


if __name__ == "__main__":
    main()
