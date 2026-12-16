import os
import sys

from . import runner


def main(argv=None) -> int:
    args = sys.argv[1:] if argv is None else argv
    on = "--identity" in args or os.environ.get("GATE_EVAL_IDENTITY_ENABLED", "").lower() in ("1", "true", "yes")
    sys.stdout.write(runner.render_markdown(runner.build_report(identity=on)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
