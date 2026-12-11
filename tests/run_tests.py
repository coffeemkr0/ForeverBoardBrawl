"""Run every check. Needs: pip install lupa pillow"""
import glob, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
tests = ["tests/check_package.py"] + sorted(glob.glob("tests/test_*.py"))
failed = []
for t in tests:
    print("== " + t, flush=True)
    if subprocess.call([sys.executable, t]) != 0:
        failed.append(t)
if failed:
    print("FAILED: " + ", ".join(failed))
    sys.exit(1)
print("all %d test files passed" % len(tests))
