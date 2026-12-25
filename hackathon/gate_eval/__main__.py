import argparse
import os
import sys

from . import own_gate, runner


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="gate_eval", description="Score a tool gate against labelled cases.")
    parser.add_argument("--identity", action="store_true", help="add the signed-identity demonstration")
    parser.add_argument("--gate", metavar="FILE.PY:FUNCTION", help="test your own gate instead of the built-in one")
    options = parser.parse_args(argv)
    if options.gate is not None:
        try:
            gate = own_gate.load(options.gate)
        except own_gate.CannotLoad as error:
            sys.stderr.write(f"{error}\n")
            return 2
        report = own_gate.evaluate(gate, runner.load_cases(), options.gate.replace("\\", "/").rpartition("/")[2])
        sys.stdout.write(own_gate.render(report))
        return 0 if report["passed"] else 1
    on = options.identity or os.environ.get("GATE_EVAL_IDENTITY_ENABLED", "").lower() in ("1", "true", "yes")
    report = runner.build_report(identity=on)
    sys.stdout.write(runner.render_markdown(report))
    score = report["gate"]["score"]
    return 0 if score["matched"] == score["scored"] and not score["missed_failures"]["count"] else 1  # HK.25


if __name__ == "__main__":
    raise SystemExit(main())
