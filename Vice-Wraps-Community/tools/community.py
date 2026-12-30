"""The Community page of Vice Wraps Extras: checks wraps that were handed in, and writes index.txt.

  python tools/community.py index            writes index.txt from the files in wraps/
  python tools/community.py accept <event>   takes the zip out of an approved issue (used by .github/workflows/accept.yml)
"""
import hashlib, io, json, math, os, re, struct, sys, urllib.request, zipfile
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
CARS = dict(l.split() for l in (ROOT / "tools/cars.txt").read_text().splitlines() if l.strip())
MOST = 25 * 1024 * 1024
FIRST, NOW = 0x3130575756565743, 0x3330575756565743
Image.MAX_IMAGE_PIXELS = 4096 * 4096


class Bad(Exception):
    pass


def title(n):  # "blista2" -> "Blista 2", the same as in Vice Wraps
    o = ""
    for i, c in enumerate(n):
        if c == "_":
            o += " "
            continue
        first = not o or o[-1] == " "
        if i and c.isdigit() and not n[i - 1].isdigit() and not first:
            o += " "
        o += c.upper() if first else c
    return o


def plain(s, most):  # what the list and a file name can have
    s = "".join(c for c in s if c.isprintable() and c not in '<>:"/\\|?*\t')
    return " ".join(s.split())[:most].strip(" .")


class In:
    def __init__(self, b):
        self.b, self.at = b, 0

    def raw(self, n):
        if n < 0 or n > len(self.b) - self.at:
            raise Bad("The wrap file is cut off")
        self.at += n
        return self.b[self.at - n:self.at]

    def u(self):
        return struct.unpack("<Q", self.raw(8))[0]

    def d(self, least):
        n = self.u()
        if n > 1000 or n < least:
            raise Bad("The wrap file has numbers that don't make sense")
        v = struct.unpack(f"<{n}d", self.raw(n * 8))
        if not all(math.isfinite(x) and abs(x) < 1e9 for x in v):
            raise Bad("The wrap file has numbers that don't make sense")
        return v

    def s(self):
        n = self.u()
        if n > 4000:
            raise Bad("The wrap file has a text that is too long")
        return self.raw(n * 2).decode("utf-16-le", "replace")

    def bytes(self):
        return self.raw(self.u())


def read_wrap(b):
    """The car, the name and how many decals. Goes through the whole file the way Vice Wraps does."""
    i = In(b)
    kind = i.u()
    if kind not in (FIRST, NOW):
        raise Bad("That isn't a wrap from Vice Wraps")
    new = kind == NOW
    car = i.bytes().decode("ascii", "replace")
    if car not in CARS:
        raise Bad("That wrap is for a car this list doesn't know")
    name = i.s()
    i.u()
    if new:
        i.d(3)
    pics = i.u()
    if not 0 < pics <= 300:
        raise Bad("There are no pictures in that wrap")
    for _ in range(pics):
        try:
            with Image.open(io.BytesIO(i.bytes())) as p:
                if p.format not in ("PNG", "JPEG", "BMP") or max(p.size) > 4096:
                    raise Bad("A picture in it is too big or of another kind")
                p.load()
        except Bad:
            raise
        except Exception:
            raise Bad("A picture in it can't be opened")
    n, seen = i.u(), 0
    if not 0 < n <= 200:
        raise Bad("There are no decals on that wrap")
    for _ in range(n):
        v = i.d(27 if new else 13)
        i.s()
        if new:
            i.s(), i.s()
            m = i.u()
            if m > 4000 or m % 4:
                raise Bad("A shape in it doesn't make sense")
            i.raw(m * 4)
        if i.u() >= pics:
            raise Bad("A decal in it has no picture")
        seen += not v[9] and not (new and v[22])
    if i.at != len(b):
        raise Bad("There is something else at the end of the file")
    if not plain(name, 40):
        raise Bad("That wrap has no name")
    return car, plain(name, 40), seen


def index():
    lines = []
    for f in (ROOT / "wraps").glob("*.vww"):
        info = json.loads(f.with_suffix(".json").read_text("utf-8"))
        b = f.read_bytes()
        car, name, decals = read_wrap(b)
        lines.append((info["date"], f.stem, ["W", f.stem, title(car), CARS[car], name, plain(info["by"], 24), str(decals), str(len(b)), hashlib.sha256(b).hexdigest(), info["date"]]))
    lines.sort(key=lambda l: l[:2], reverse=True)  # the newest first
    text = "# Made by tools/community.py. Don't change it by hand.\n" + "".join("\t".join(l[2]) + "\n" for l in lines)
    (ROOT / "index.txt").write_text(text, "utf-8", newline="\n")
    print(f"{len(lines)} wraps")


def take_in(z, by, number, date):
    try:
        with zipfile.ZipFile(io.BytesIO(z)) as q:
            for one, most in (("wrap.vww", MOST), ("preview.png", 2 << 20)):
                if one not in q.namelist() or q.getinfo(one).file_size > most:
                    raise Bad("Use the zip that Share My Wrap makes, as it is")
            b, p = q.read("wrap.vww"), q.read("preview.png")
    except (zipfile.BadZipFile, OSError):
        raise Bad("That zip can't be opened")
    car, name, decals = read_wrap(b)
    try:
        with Image.open(io.BytesIO(p), formats=["PNG"]) as im:
            small = im.convert("RGBA")
    except Exception:
        raise Bad("The preview can't be opened")
    small.thumbnail((720, 360))
    slug = re.sub(r"[^a-z0-9]+", "-", f"{car}-{name}".lower()).strip("-")[:44].strip("-")
    stem = f"{slug}-{number}"
    small.save(ROOT / "previews" / f"{stem}.png", optimize=True)
    (ROOT / "wraps" / f"{stem}.vww").write_bytes(b)
    (ROOT / "wraps" / f"{stem}.json").write_text(json.dumps({"by": by, "date": date, "issue": number}) + "\n", "utf-8")
    return f"**{name}** for the {title(car)} is in, with {decals} decal{'' if decals == 1 else 's'}. It shows up in the game within about five minutes."


def accept(event):
    e = json.loads(Path(event).read_text("utf-8"))["issue"]
    found = re.findall(r"https://github\.com/user-attachments/files/\d+/[\w.%()+-]+\.zip", e.get("body") or "")
    try:
        if len(set(found)) != 1:
            raise Bad("I need exactly one zip in the issue")
        try:
            with urllib.request.urlopen(found[0], timeout=60) as r:
                z = r.read(MOST + 1)
        except OSError:
            raise Bad("The zip couldn't be downloaded. Take the label off and put it on again")
        if len(z) > MOST:
            raise Bad("The zip is over 25 MB")
        said, good = take_in(z, e["user"]["login"], int(e["number"]), e["created_at"][:10]), True
        index()
    except Bad as x:
        said, good = f"This one couldn't be added: {x}.", False
    Path("said.txt").write_text(said, "utf-8")
    if out := os.environ.get("GITHUB_OUTPUT"):
        with open(out, "a") as f:
            f.write(f"good={'true' if good else 'false'}\n")
    print(said)


if __name__ == "__main__":
    if sys.argv[1:] == ["index"]:
        index()
    elif len(sys.argv) == 3 and sys.argv[1] == "accept":
        accept(sys.argv[2])
    else:
        sys.exit(__doc__)
