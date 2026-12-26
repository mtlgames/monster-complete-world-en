"""insert.py: put the text engine and the English text into an unpacked disc tree (build.py calls apply()).

Text comes as {entry id: text}; an id that is missing or empty keeps its Japanese. Nothing here shortens a string:
one that can't fit its place is an error naming the id.
"""
import json
import re
import struct
import subprocess
from pathlib import Path

import copies
import fonts
import mcw
import mcw_text
from copies import EXE_BASE, dec

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "work/asm"
FREE, FREE_END = 0x801110CC, 0x80120F9A  # the kanji font: 2965 glyphs of 22 bytes; window templates follow it
INK_TABLES = (0x80121090, 0x80121190)
STRLEN = 0x800EB1FC
UI_CODE = (0x80020000, 0x800E9D00)  # strlen callers in here lay text out; the ones after are string and memory code
TOKEN = re.compile(r"\{\w+\}")
# One Japanese string, two meanings: {id: {pointer's offset or the lui's: English there, None = asm/text.asm does it}}
OTHER_USE = {
    "exe_13e580": {0x633EC: None, 0x88764: b"/", 0x8890C: b"/"},  # Monday; calendar heading; "Held on: 1/4" (arena)
    "exe_13e584": {0x88780: b"", 0x88928: b""},  # Sunday; the day after that slash
    "exe_000c8c": {0x12F28: b"Blood Type"},  # no pad: it lines up with "Team Name" and "Birthday"
    "exe_13e284": {0x121D0: b""},  # "1/1 (M/D)"; the box that asks for the month alone
    "exe_13e288": {0x126A8: b""},  # and for the day
    "exe_13e988": {0xBD7B4: b""},  # the slash of a date; "Best month: 5" in the album
    # level-up table: bytes below 0x20 move the pen that many px; every number starts at px 48
    "exe_13e4ac": {0x55DD0: "＋".encode("cp932") + b"\x1f\x04"},  # the bonus under Gold Earned, in line with the sums around it
    "exe_13e4a4": {0x54254: b"HP\x1f\x05"},
    "exe_13e4b0": {0x543D0: b"Attack\x10"},
    "exe_13e4b8": {0x5455C: b"Defense\x08"},
    "exe_13e4c0": {0x546E8: b"Speed\x12"},
    "exe_13e4c8": {0x54874: b"Magic\x15"},
    # The shop builds アイテム + 買う, 売っている + アイテム + を + 買えます and so on: the whole line in one piece, the others empty
    "exe_005ac8": {0x116A24: b""},
    "exe_13e67c": {0x116A28: b"Buy Items"},
    "exe_13e674": {0x116A2C: b"Sell Items"},
    "exe_005abc": {0x116A34: b""},
    "exe_005ab0": {0x116A38: b""},
    "exe_13e670": {0x116A3C: b""},
    "exe_005a9c": {0x116A40: b"Buy and sell items"},
    "exe_005a88": {0x116A44: b"Hear about the items"},
    "exe_005990": {0x116A84: b"Buy what the shop has"},
    "exe_005984": {0x116A88: b"Sell what you carry"},
}


def encode(text, table, csv=False):
    """English text -> bytes: ASCII as it is, Shift-JIS for the rest, {codes} from the table."""
    out, i = bytearray(), 0
    while i < len(text):
        m = TOKEN.match(text, i)
        if m:
            # CSV text keeps the game's own newline: a raw 0x0A ends the record there
            out += b"\x0a" if m[0] == "{nl}" and not csv else table.encode(m[0])
            i = m.end()
            continue
        c = text[i]
        if c == "#":
            raise ValueError(f"'#' starts a substitution code: {text!r}")
        if c == ";" and csv:
            raise ValueError(f"the game finds a description by counting ';': {text!r}")
        if c == '"' and csv:
            out.append(0x7F)  # a second quote glyph: 0x22 ends the CSV field
        elif " " <= c <= "~":
            out.append(ord(c))
        else:
            out += table.encode(c)
        i += 1
    return bytes(out)


def assemble(exe_path):
    """Run armips on the EXE in place; return its symbols."""
    exe_path = Path(exe_path).resolve()  # armips runs in WORK
    WORK.mkdir(parents=True, exist_ok=True)
    g = fonts.glyphs()
    (WORK / "font.bin").write_bytes(fonts.font_bin(g))
    (WORK / "small.bin").write_bytes(fonts.small_bin(g))
    armips = next((ROOT / "tools/armips").rglob("armips*"), None)
    armips = next((p for p in (ROOT / "tools/armips").rglob("*") if p.stem == "armips" and p.is_file()), armips)
    sym = WORK / "text.sym"
    res = subprocess.run(
        [str(armips), str(ROOT / "asm/text.asm"), "-erroronwarning", "-sym", str(sym),
         "-equ", "FREE", hex(FREE),
         "-strequ", "EXE_IN", str(exe_path), "-strequ", "EXE_OUT", str(exe_path) + ".new",
         "-strequ", "FONT_BIN", str(WORK / "font.bin"), "-strequ", "SMALL_BIN", str(WORK / "small.bin")],
        stdin=subprocess.DEVNULL, capture_output=True, text=True, cwd=WORK)
    if res.returncode:
        raise SystemExit(f"armips failed:\n{res.stdout}{res.stderr}")
    Path(str(exe_path) + ".new").replace(exe_path)
    out = {}
    for line in sym.read_text(encoding="utf-8", errors="replace").splitlines():
        p = line.split()
        if len(p) == 2 and re.fullmatch(r"[0-9A-Fa-f]{8}", p[0]):
            out[p[1].lower()] = int(p[0], 16)
    return out


def jal(addr):
    return 0x0C000000 | (addr >> 2) & 0x3FFFFFF


class Exe:
    """The EXE with the engine in: places strings in the freed kanji font and repoints every reference."""

    def __init__(self, original, path):
        self.original = original
        self.sym = assemble(path)
        self.data = bytearray(path.read_bytes())
        assert len(self.data) == len(original)
        self.at, self.stubs = self.sym["free_end"], {}
        self.targets = copies.jump_targets(original)
        self.pool, self.refs = {}, {}
        self.writes, self.table = {}, mcw_text.load_table()  # writes: {(offset, new): what the dump must hold there}

        # text styles 2 and 3 take the ink colour from a 16x16 table per cell, with the outline's colour outside a 13 px
        # character and a left-to-right gradient. English letters cross cells: one colour per row, all the way
        for table in INK_TABLES:
            for row in range(1, 12):
                at = table - EXE_BASE + row * 16
                self.put(at, bytes([self.data[at + 7]]) * 16)

    def put(self, off, new, orig=None):
        """Every write to the EXE goes through here, so romdiff can check it (tools/insert_check.py)."""
        self.writes[off, bytes(new)] = orig or self.original[off:off + len(new)]
        self.data[off:off + len(new)] = new

    def held(self, off, jp, n):
        """The n bytes the dump must hold at off for a write over the string jp."""
        return (self.table.encode(jp) + b"\0" + self.original[off:off + n][len(self.table.encode(jp)) + 1:])[:n]

    def word(self, off, value=None, orig=None):
        if value is None:
            return struct.unpack_from("<I", self.data, off)[0]
        self.put(off, struct.pack("<I", value), orig and struct.pack("<I", orig))

    def alloc(self, blob, align=1):
        self.at = (self.at + align - 1) // align * align
        addr = self.at
        self.at += len(blob)
        if self.at > FREE_END:
            raise SystemExit(f"text pool full: {self.at - FREE_END} bytes over")
        self.put(addr - EXE_BASE, blob)
        return addr

    def name(self, raw, limit):
        """A table field of `limit` bytes: the name itself, or a 3-byte stand-in for a longer one (asm: decode)."""
        return (raw if len(raw) <= limit else self.ref(raw)).ljust(limit, b"\0")

    def ref(self, raw):
        i = self.refs.setdefault(raw, len(self.refs))
        assert i < 127 * 127
        return bytes([0x0E, 0x80 + i % 127, 0x80 + i // 127])

    def finish(self):
        """Write the long names and their pointer list."""
        if self.refs:
            ptrs = [self.alloc(raw + b"\0") for raw in self.refs]
            table = self.alloc(struct.pack(f"<{len(ptrs)}I", *ptrs), 4)
            self.word(self.sym["ref_table"] - EXE_BASE, table)
            self.word(self.sym["ref_table"] - EXE_BASE + 4, len(ptrs))
        return FREE_END - self.at

    def layout_strlen(self):
        """Layout code measures the drawn width instead of counting bytes."""
        n = 0
        for off in range(UI_CODE[0] - EXE_BASE, UI_CODE[1] - EXE_BASE, 4):
            if self.word(off) == jal(STRLEN):
                self.word(off, jal(self.sym["vlen"]), jal(STRLEN))
                n += 1
        return n

    def stub(self, reg, dst, off):
        """A call that copies the text at reg to off(dst) up to its NUL (asm: copy_text)."""
        key = (reg, dst, off)
        if key not in self.stubs:
            at = off + (8 if dst == 29 else 0)
            code = [0x27BDFFF8,                                     # addiu sp,sp,-8
                    0xAFB80000,                                     # sw t8,0(sp)
                    0x00000021 | reg << 21 | 24 << 11,              # addu t8,reg,zero
                    0x08000000 | (self.sym["copy_text"] >> 2) & 0x3FFFFFF,  # j copy_text
                    0x24000000 | dst << 21 | 1 << 16 | at & 0xFFFF]  # addiu at,dst,off
            self.stubs[key] = self.alloc(struct.pack("<5I", *code), 4)
        return self.stubs[key]

    def place(self, e, raw):
        """One pool string: in place when it fits, else moved with every reference."""
        off = int(e["off"], 16)
        old = self.original[off:self.original.index(b"\0", off)]
        sites = [(int(a, 16), int(b, 16)) for a, b in e["lui_refs"]]
        ptrs = [int(p, 16) for p in e["ptrs"]]
        for site, other in OTHER_USE.get(e["id"], {}).items():
            pair = next((s for s in sites if s[0] == site), None)
            assert pair or site in ptrs, f"{e['id']}: nothing points at it from {site:#x}"
            sites, ptrs = [s for s in sites if s != pair], [p for p in ptrs if p != site]
            if other is not None:
                c = copies.find(self.original, off, pair[1]) if pair else None
                if c is not None:
                    why = copies.check(self.original, c, len(old), self.targets)
                    assert not why, f"{e['id']}: fixed-length copy at {site:#x}: {why}"
                    self.unroll(c)
                self.point(self.alloc(other + b"\0"), [] if pair else [site], [pair] if pair else [], off)
        if e["id"] in OTHER_USE and not (sites or ptrs or e["gp_refs"]):
            return  # every use has its own text
        found = []
        fixed = len(old) if e["gp_refs"] else None
        for _, lo in sites:
            c = copies.find(self.original, off, lo)
            if c is not None:
                why = copies.check(self.original, c, len(old), self.targets)
                if why:
                    fixed = len(old)
                else:
                    found.append(c)
        if fixed is not None or not (sites or ptrs):
            if len(raw) > len(old):
                raise ValueError(f"{e['id']}: {len(raw)} bytes, only {len(old)} fit (string can't move)")
            # the game copies a fixed count: keep the length, NULs after the text
            self.put(off, raw.ljust(len(old), b"\0"), self.held(off, e["jp"], len(old)))
            return
        for c in found:
            self.unroll(c)
        if len(raw) <= e["max"]:
            self.put(off, raw.ljust(e["max"] + 1, b"\0"), self.held(off, e["jp"], e["max"] + 1))
            return
        if raw not in self.pool:
            self.pool[raw] = self.alloc(raw + b"\0")
        self.point(self.pool[raw], ptrs, sites, off)

    def unroll(self, c):
        """A fixed-length inline copy becomes a call that copies up to the NUL."""
        first, *rest = c.owned
        self.word(first, jal(self.stub(c.reg, *c.dst)))
        for o in rest:
            self.word(o, 0)

    def point(self, addr, ptrs, sites, was):
        for p in ptrs:
            self.word(p, addr, EXE_BASE + was)
        for hi, lo in sites:
            ori = dec(self.word(lo))[0] == 0x0D
            high = addr >> 16 if ori else (addr + 0x8000) >> 16
            self.word(hi, self.word(hi) & 0xFFFF0000 | high)
            self.word(lo, self.word(lo) & 0xFFFF0000 | addr & 0xFFFF)


def load_script():
    """{file name: entries}"""
    return {p.name: json.loads(p.read_text(encoding="utf-8")) for p in sorted((ROOT / "script").glob("*.json"))}


def fit(e, raw, limit):
    if len(raw) > limit:
        raise ValueError(f"{e['id']}: {len(raw)} bytes, only {limit} fit")
    return raw


def apply(tree, text, script=None):
    """Patch the tree. text: {id: English}. Raises ValueError listing every string that doesn't fit."""
    tree, script = Path(tree), script or load_script()
    table, errors = mcw_text.load_table(), []

    def raw_of(e, csv=False):
        t = text.get(e["id"])
        return encode(t, table, csv) if t else None

    def attempt(fn, *args):
        try:
            return fn(*args)
        except ValueError as err:
            errors.append(str(err))

    path = tree / "SLPS_018.70"
    original = path.read_bytes()
    exe = Exe(original, path)
    exe.layout_strlen()
    for name in ("exe_rodata.json", "exe_sdata.json"):
        for e in script[name]:
            raw = attempt(raw_of, e)
            if raw is not None:
                attempt(exe.place, e, raw)
    for e in script["exe_tables.json"]:
        raw = attempt(raw_of, e)
        if raw is not None:
            off = int(e["off"], 16)
            exe.put(off, exe.name(raw, e["max"]), exe.held(off, e["jp"], e["max"]))

    eve_path = tree / "IV_DAT.EVE"
    eve = bytearray(eve_path.read_bytes())
    blocks = {}
    for name in script:
        if name.startswith("eve_"):
            for e in script[name]:
                raw = attempt(raw_of, e)
                if raw is not None:
                    blocks.setdefault(e["block"], {})[e["op_idx"], e["sub_idx"]] = raw
    size = mcw_text.EVE_BLOCK_SIZE
    for b, override in blocks.items():
        parsed = mcw_text.parse_eve_block(bytes(eve[b * size:(b + 1) * size]))
        try:
            eve[b * size:(b + 1) * size] = mcw_text.build_eve_block(parsed, override)
        except ValueError as err:
            errors.append(f"event block {b}: {err}")
    eve_path.write_bytes(eve)

    def archive(name, edit):
        items, style = mcw.unpack((tree / name).read_bytes())
        done = []
        for ident, payload in items:
            new = edit(ident, payload)
            done.append((ident, payload if new is None else new))
            assert len(done[-1][1]) == len(payload)
        (tree / name).write_bytes(mcw.pack(done, style))

    maps = {e["entry"]: e for e in script["mid_maps.json"]}

    def csv_entry(payload, entries, parse=mcw_text.parse_desc_csv, build=mcw_text.build_desc_csv):
        """The entry with its English, the same size as before (load buffers are fixed): growth eats the filler."""
        over = {e["idx"]: raw for e in entries if (raw := attempt(raw_of, e, True)) is not None}
        if not over:
            return None
        parsed = parse(payload)
        tail, parsed["tail"] = parsed["tail"], b""
        new = build(parsed, over)
        for i in sorted(over, key=lambda i: -len(over[i])):
            if len(new) <= len(payload):
                break
            over[i] = exe.ref(over[i])  # move the longest ones out until the rest fits
            new = build(parsed, over)
        if len(new) > len(payload):
            errors.append(f"{entries[0]['id']}...: {len(new)} bytes together, the entry has {len(payload)}")
            return None
        return new + tail[:len(payload) - len(new)].ljust(len(payload) - len(new), b"\0")

    def edit_mid(ident, payload):
        if ident == 900:
            # items 97 and 98 have no row: the game shows whatever memory follows, and that can hang the English engine
            return csv_entry(payload, script["mid_items.json"],
                             build=lambda *a: mcw_text.build_desc_csv(*a) + b'"";\r\n' * 2)
        e = maps.get(ident)
        raw = attempt(raw_of, e) if e else None
        if raw is None:
            return None
        return payload[:4] + exe.name(raw, e["max"]) + payload[4 + e["max"]:]

    archive("M_ID.DAT", edit_mid)
    archive("M_MONS.DAT", lambda i, p: csv_entry(p, script["mmons_desc.json"]) if i == 300 else None)

    quotes = {}
    for e in script["sbat_quotes.json"]:
        quotes.setdefault(e["entry"], []).append(e)
    title = script["mc_title.json"][0]

    def edit_sbat(ident, payload):
        if ident in quotes:
            return csv_entry(payload, quotes[ident], mcw_text.parse_quote_csv, mcw_text.build_quote_csv)
        if ident == title["entry"]:
            t = text.get(title["id"])
            if t:
                # the console's memory card screen has no half-width letters: full-width Shift-JIS
                raw = attempt(fit, title, wide(t), title["max"])
                if raw:
                    return payload[:4] + raw.ljust(title["max"], b"\0") + payload[4 + title["max"]:]

    sbat = tree / "SBAT_CHR.DAT"
    data = bytearray(sbat.read_bytes())
    fonts.patch_atlas(data, fonts.glyphs())
    sbat.write_bytes(data)
    archive("SBAT_CHR.DAT", edit_sbat)
    exe.left = exe.finish()
    path.write_bytes(exe.data)
    if errors:
        raise ValueError(f"{len(errors)} strings don't fit:\n  " + "\n  ".join(errors[:60]))
    return exe


def wide(t):
    return "".join("\u3000" if c == " " else chr(ord(c) + 0xFEE0) if "!" <= c <= "~" else c for c in t).encode("cp932")
