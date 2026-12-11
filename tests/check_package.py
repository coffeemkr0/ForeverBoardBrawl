"""Static checks: the .toc lists real files, every unit/hero has art, the Lua files parse, and the
version in the .toc has a CHANGELOG section."""
import glob, os, re, sys
from lupa.lua51 import LuaRuntime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
errors = []

toc = open("ForeverBoardBrawl.toc", encoding="utf-8").read().splitlines()
files = [l.strip() for l in toc if l.strip() and not l.startswith("##")]
for f in files:
    if not os.path.isfile(f):
        errors.append("toc lists a missing file: " + f)
for f in glob.glob("*.lua"):
    if f not in files:
        errors.append(f + " is not listed in the .toc")
icon = next((l.split(":", 1)[1].strip() for l in toc if l.startswith("## IconTexture:")), None)
if not icon or not os.path.isfile(icon.replace("Interface\\AddOns\\ForeverBoardBrawl\\", "").replace("\\", "/") + ".tga"):
    errors.append("the .toc IconTexture does not point at a file in Textures/")
version = next((l.split(":", 1)[1].strip() for l in toc if l.startswith("## Version:")), None)
if not version:
    errors.append("no ## Version: line")
elif not re.search(r"^## %s\b" % re.escape(version), open("CHANGELOG.md", encoding="utf-8").read(), re.M):
    errors.append("CHANGELOG.md has no '## %s' section" % version)

lua = LuaRuntime()
load = lua.eval("function(s, n) local f, e = loadstring(s, n) return e end")
for f in glob.glob("*.lua"):
    err = load(open(f, encoding="utf-8").read(), f)
    if err:
        errors.append("syntax error: %s" % err)

# every unit, token and hero has a portrait in the atlas, and the atlas file exists
art = open("Art.lua", encoding="utf-8").read()
core = open("Core.lua", encoding="utf-8").read()
names = re.findall(r'\{ name = "([^"]+)",\s+atk = ', core) + re.findall(r'kind = "summon", name = "([^"]+)"', core) \
    + re.findall(r'\{ name = "([^"]+)", power = ', core)
for n in names:
    if '["%s"]' % n not in art:
        errors.append("no portrait for " + n)
for f in ("Textures/Units.tga", "Textures/AddonIcon.tga", "Textures/MinimapIcon.tga") + tuple("Sounds/%s.ogg" % s for s in (
        "swing_1", "swing_2", "hit_1", "hit_2", "hit_3", "crit", "shield", "death_1", "death_2", "summon", "win",
        "lose", "click", "start")):
    if not os.path.isfile(f):
        errors.append("missing " + f)

if errors:
    print("\n".join(errors))
    sys.exit(1)
print("package checks ok (%d lua files, %d portraits)" % (len(files), len(names)))
