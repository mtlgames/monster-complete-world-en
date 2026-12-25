"""mcw_text.py: exact text extraction, roundtrip rebuild, pointer verification, and coverage checks.

Covers every text source on Monster Complete World (PS1, SLPS-01870):
  - SLPS_018.70: rodata (0x00800..0x0C600), sdata (0x13E134..0x13F440), fixed-width tables
  - IV_DAT.EVE:  event script blocks 0..1500 (12 opcodes, intra-block jump offsets)
  - M_ID.DAT:    map names (ids 1..365, offset 4), item descriptions CSV (id 900)
  - M_MONS.DAT:  monster descriptions CSV (id 300)
  - SBAT_CHR.DAT: battle quote CSVs (ids 361..508), memory-card title (id 1329)
"""
import collections
import re
import struct
from pathlib import Path

import mcw
from tbl import Table

ROOT = Path(__file__).resolve().parents[1]
EXE_BASE = 0x8000F800
EXE_GP = 0x8014D934
EXE_CODE_END = 0x0FE000

RODATA_RANGE = (0x00800, 0x0C600)
SDATA_RANGE = (0x13E134, 0x13F440)
FONT_RANGE = (0x0FEBC4, 0x1117B2)  # 524 non-kanji + 2965 JIS-L1 kanji, 22 B/glyph
EVE_BLOCK_SIZE = 0x1000
EVE_EVENT_COUNT = 1501
EVE_TOTAL_BLOCKS = 2500
EVE_FILLER_CYCLE = b">><< IDEA FACTORY CdMixFile by Minku "
EVE_FILLER_MARKER = b"IDEA FACTORY CdMixFile by Minku"

# Fixed-width tables in SLPS_018.70 (all offsets are file offsets; RAM = off + EXE_BASE).
# Each entry: (group, start_off, stride, count, fields) where field = (sub_name, rel_off, byte_cap_incl_nul)
# byte_cap_incl_nul strictly excludes any adjacent non-zero data byte.
EXE_FIXED_TABLES = [
    ("quiz_grid",      0x111A98, 0x15,   9, [("row",     0x00, 21)]),
    ("save_defaults",  0x11750C, 0x50,   3, [("hero",    0x00, 17), ("team",    0x11, 17)]),
    ("monsters",       0x117639, 0x3C, 181, [("name",    0x00, 17)]),
    ("init_party_mon", 0x11D3F9, 0x11,   1, [("name",    0x00, 17)]),
    ("init_items",     0x11DFBD, 0x1A,   3, [("name",    0x00, 17)]),
    ("item_template",  0x11E2C9, 0x11,   1, [("name",    0x00, 17)]),
    ("items",          0x11E34D, 0x1A,  99, [("name",    0x00, 17)]),
    ("skills",         0x11F27C, 0x1C, 141, [("name",    0x00, 17)]),
    ("default_team",   0x1202D2, 0x68,   1, [("leader",  0x13, 17), ("title",   0x3C, 20), ("partner", 0x50, 16)]),
    ("teams",          0x12033A, 0x68,  20, [("name",    0x01, 17), ("leader",  0x13, 17), ("title",   0x3C, 20), ("partner", 0x50, 16)]),
    ("team_name_last", 0x120B5B, 0x11,   1, [("name",    0x00, 17)]),
    ("announcer",      0x120F35, 0x29,  60, [("line",    0x00, 40)]),
    ("titles",         0x121A40, 0x11,  23, [("name",    0x00, 17)]),
]

# IV_DAT.EVE opcode table (verified across all 1501 event blocks: 0 errors, 0 bad jump targets).
EVE_OPCODES = {
    0x0002: "str",      # inline NUL-terminated dialogue string
    0x0003: "u32_off",  # intra-block jump to byte offset
    0x0005: "0",        # wait / page break
    0x0006: "end",      # end of block
    0x0007: "u16",      # 1 u16 arg
    0x0008: "u16",      # speaker / portrait id
    0x0009: "str4",     # 4 inline NUL-terminated strings (success, no money, full, other)
    0x000A: "0",        # 0 args
    0x000B: "u16_u32",  # (id, target_event_block_id)
    0x000C: "u16_u16",  # 2 u16 args
    0x0010: "choice",   # NUL-terminated choice text + 3 u32 intra-block offsets
    0x0011: "0",        # 0 args
}

DESC_CSV_RE = re.compile(rb'(")([^"]*)(")(\s*;[ \t]*(?:/\*[^*]*\*/)?)(\r?\n)?')
QUOTE_CSV_RE = re.compile(rb'(")([^"]*)(")(/\*[0-9]+\*/)(\r?\n)?')


def load_table(path=None):
    return Table.load(path or (ROOT / "tbl/jp.tbl"))


def _s16(x):
    return x - 0x10000 if x & 0x8000 else x


def is_sjis_wide(data, i):
    if i + 1 >= len(data):
        return False
    b0, b1 = data[i], data[i + 1]
    if not (0x40 <= b1 <= 0xFC and b1 != 0x7F):
        return False
    c = (b0 << 8) | b1
    return (0x8140 <= c <= 0x84BE) or (0x889F <= c <= 0x9FFC) or (0xE040 <= c <= 0xEAA4)


def has_jp_char(text):
    return any(
        ("\u3000" <= c <= "\u30ff")
        or ("\u4e00" <= c <= "\u9fff")
        or ("\uff01" <= c <= "\uff5e")
        for c in text
    )


def has_kana_or_kanji(text):
    return any(("\u3040" <= c <= "\u30ff") or ("\u4e00" <= c <= "\u9fff") for c in text)


def read_cstr(data, off, max_len=512):
    j = off
    end = min(len(data), off + max_len)
    while j < end and data[j] != 0:
        b = data[j]
        if is_sjis_wide(data, j):
            j += 2
        elif 0x20 <= b < 0x7F:
            j += 1
        else:
            return None
    if j == off or j >= end or data[j] != 0:
        return None
    raw = bytes(data[off:j])
    try:
        dec = raw.decode("cp932")
    except UnicodeDecodeError:
        return None
    return raw, dec


# ---------------------------------------------------------------------------
# IV_DAT.EVE
# ---------------------------------------------------------------------------

def eve_filler_split(blk):
    """Split a 4 KB IV_DAT.EVE block into (code_end, filler_bytes)."""
    idx = blk.find(EVE_FILLER_MARKER)
    if idx == -1:
        return len(blk), b""
    # In EVE_FILLER_CYCLE, 'I' of "IDEA FACTORY" sits at index 5.
    end = idx
    cp = 5
    while end > 0:
        cp = (cp - 1) % len(EVE_FILLER_CYCLE)
        if blk[end - 1] == EVE_FILLER_CYCLE[cp]:
            end -= 1
        else:
            break
    return end, bytes(blk[end:])


def parse_eve_block(blk):
    """Parse one 4 KB IV_DAT.EVE event block into structured ops preserving filler and jump targets."""
    if len(blk) != EVE_BLOCK_SIZE:
        raise ValueError(f"expected {EVE_BLOCK_SIZE}-byte block, got {len(blk)}")
    fend, filler = eve_filler_split(blk)
    ops = []
    off_to_idx = {}
    pos = 0
    while pos + 2 <= fend:
        start = pos
        off_to_idx[start] = len(ops)
        op = struct.unpack_from("<H", blk, pos)[0]
        pos += 2
        kind = EVE_OPCODES.get(op)
        if kind is None:
            raise ValueError(f"unknown IV_DAT opcode {op:#06x} at {start:#x}")
        if kind == "end":
            ops.append({"op": op, "off": start, "kind": kind})
            break
        elif kind == "0":
            ops.append({"op": op, "off": start, "kind": kind})
        elif kind == "u16":
            (a,) = struct.unpack_from("<H", blk, pos)
            pos += 2
            ops.append({"op": op, "off": start, "kind": kind, "args": [a]})
        elif kind == "u16_u16":
            a, b = struct.unpack_from("<HH", blk, pos)
            pos += 4
            ops.append({"op": op, "off": start, "kind": kind, "args": [a, b]})
        elif kind == "u16_u32":
            a, b = struct.unpack_from("<HI", blk, pos)
            pos += 6
            ops.append({"op": op, "off": start, "kind": kind, "args": [a, b]})
        elif kind == "u32_off":
            (target,) = struct.unpack_from("<I", blk, pos)
            pos += 4
            ops.append({"op": op, "off": start, "kind": kind, "targets": [target]})
        elif kind in ("str", "str4"):
            n = 4 if kind == "str4" else 1
            strs = []
            for _ in range(n):
                nul = blk.find(b"\x00", pos, fend)
                if nul == -1:
                    raise ValueError(f"unterminated {kind} at {pos:#x}")
                strs.append((pos, bytes(blk[pos:nul])))
                pos = nul + 1
            ops.append({"op": op, "off": start, "kind": kind, "strs": strs})
        elif kind == "choice":
            nul = blk.find(b"\x00", pos, fend)
            if nul == -1:
                raise ValueError(f"unterminated choice at {start:#x}")
            spos, sraw = pos, bytes(blk[pos:nul])
            pos = nul + 1
            targets = list(struct.unpack_from("<III", blk, pos))
            pos += 12
            ops.append({"op": op, "off": start, "kind": kind, "strs": [(spos, sraw)], "targets": targets})
    if pos != fend:
        raise ValueError(f"event block ended at {pos:#x}, expected {fend:#x}")
    # Resolve every jump target to its target op index.
    for entry in ops:
        if "targets" in entry:
            idxs = []
            for t in entry["targets"]:
                if t not in off_to_idx:
                    raise ValueError(f"op {entry['op']:#x} jump target {t:#x} not on instruction start")
                idxs.append(off_to_idx[t])
            entry["target_idxs"] = idxs
    return {"ops": ops, "filler": filler}


def build_eve_block(parsed, str_override=None):
    """Rebuild a 4 KB IV_DAT.EVE block, relocating all intra-block jump offsets.

    str_override: optional dict mapping (op_idx, sub_idx) -> raw bytes (without trailing NUL).
    """
    str_override = str_override or {}
    ops = parsed["ops"]
    # Pass 1: compute new byte offset of every op.
    new_offs = []
    pos = 0
    for oi, entry in enumerate(ops):
        new_offs.append(pos)
        kind = entry["kind"]
        pos += 2
        if kind in ("0", "end"):
            pass
        elif kind == "u16":
            pos += 2
        elif kind in ("u16_u16", "u32_off"):
            pos += 4
        elif kind == "u16_u32":
            pos += 6
        elif kind in ("str", "str4"):
            for si, (_, raw) in enumerate(entry["strs"]):
                b = str_override.get((oi, si), raw)
                pos += len(b) + 1
        elif kind == "choice":
            b = str_override.get((oi, 0), entry["strs"][0][1])
            pos += len(b) + 1 + 12

    if pos > EVE_BLOCK_SIZE:
        raise ValueError(f"rebuilt event block overflows 4 KB: {pos} > {EVE_BLOCK_SIZE}")

    # Pass 2: emit bytes with relocated jump targets.
    out = bytearray()
    for oi, entry in enumerate(ops):
        op = entry["op"]
        kind = entry["kind"]
        out += struct.pack("<H", op)
        if kind in ("0", "end"):
            pass
        elif kind == "u16":
            out += struct.pack("<H", entry["args"][0])
        elif kind == "u16_u16":
            out += struct.pack("<HH", *entry["args"])
        elif kind == "u16_u32":
            out += struct.pack("<HI", *entry["args"])
        elif kind == "u32_off":
            out += struct.pack("<I", new_offs[entry["target_idxs"][0]])
        elif kind in ("str", "str4"):
            for si, (_, raw) in enumerate(entry["strs"]):
                out += str_override.get((oi, si), raw) + b"\x00"
        elif kind == "choice":
            out += str_override.get((oi, 0), entry["strs"][0][1]) + b"\x00"
            out += struct.pack("<III", *(new_offs[ti] for ti in entry["target_idxs"]))

    assert len(out) == pos
    rem = EVE_BLOCK_SIZE - len(out)
    filler = parsed["filler"]
    if len(filler) == rem:
        out += filler
    else:
        # Preserve exact filler tail alignment when block length changes.
        cyc = EVE_FILLER_CYCLE
        out += (cyc * ((rem // len(cyc)) + 2))[:rem]
    return bytes(out)


def extract_eve(eve_bytes, table):
    """Extract all dialogue and choice strings from IV_DAT.EVE blocks 0..1500."""
    entries = []
    for b in range(EVE_EVENT_COUNT):
        blk = eve_bytes[b * EVE_BLOCK_SIZE:(b + 1) * EVE_BLOCK_SIZE]
        parsed = parse_eve_block(blk)
        speaker = None
        for oi, op_entry in enumerate(parsed["ops"]):
            if op_entry["op"] == 0x0008:
                speaker = op_entry["args"][0]
            if "strs" not in op_entry:
                continue
            kind = op_entry["kind"]
            for si, (spos, sraw) in enumerate(op_entry["strs"]):
                jp, consumed = table.decode(sraw, 0, length=len(sraw))
                assert consumed == len(sraw)
                if kind == "str":
                    group = "eve_dialogue"
                elif kind == "choice":
                    group = "eve_choice"
                else:
                    group = f"eve_shop_{si}"
                item = {
                    "id": f"eve_{b:04d}_{oi:03d}_{si}",
                    "block": b,
                    "op_idx": oi,
                    "sub_idx": si,
                    "op": f"{op_entry['op']:#06x}",
                    "off": f"{spos:#x}",
                    "group": group,
                    "jp": jp,
                    "en": "",
                    "max": None,
                    "status": "todo" if sraw else "empty",
                    "notes": f"speaker={speaker}" if speaker is not None else "",
                }
                entries.append(item)
    return entries


# ---------------------------------------------------------------------------
# CSV Archives (M_ID 900, M_MONS 300, SBAT_CHR 361..508)
# ---------------------------------------------------------------------------

def parse_desc_csv(payload):
    """Parse M_ID.DAT id 900 or M_MONS.DAT id 300 preserving every byte for exact roundtrip."""
    end = payload.rfind(b"*/")
    if end == -1:
        raise ValueError("no */ comment marker in desc CSV")
    # Include the last complete record ending at or before `end + 2`.
    records = []
    pos = 0
    while pos < len(payload):
        m = DESC_CSV_RE.match(payload, pos)
        if not m:
            break
        records.append({
            "raw": m.group(2),
            "mid": m.group(4),
            "eol": m.group(5) or b"",
        })
        pos = m.end()
    return {"records": records, "tail": bytes(payload[pos:])}


def build_desc_csv(parsed, str_override=None, pad_to=None):
    str_override = str_override or {}
    out = bytearray()
    for i, rec in enumerate(parsed["records"]):
        raw = str_override.get(i, rec["raw"])
        out += b'"' + raw + b'"' + rec["mid"] + rec["eol"]
    out += parsed["tail"]
    if pad_to is not None:
        if len(out) > pad_to:
            raise ValueError(f"desc CSV grew past {pad_to}: {len(out)}")
        out += b"\x00" * (pad_to - len(out))
    return bytes(out)


def extract_desc_csv(payload, table, prefix, group):
    parsed = parse_desc_csv(payload)
    entries = []
    for i, rec in enumerate(parsed["records"]):
        raw = rec["raw"]
        jp, consumed = table.decode(raw, 0, length=len(raw))
        assert consumed == len(raw)
        comment = rec["mid"].decode("cp932", errors="replace").strip()
        entries.append({
            "id": f"{prefix}_{i:03d}",
            "idx": i,
            "group": group,
            "jp": jp,
            "en": "",
            "max": None,
            "status": "todo" if raw else "empty",
            "notes": comment,
        })
    return entries


def parse_quote_csv(payload):
    """Parse one SBAT/SBAT_CHR battle quote CSV entry (3 quoted lines with /*0*/../*2*/)."""
    records = []
    pos = 0
    while pos < len(payload):
        m = QUOTE_CSV_RE.match(payload, pos)
        if not m:
            break
        records.append({
            "raw": m.group(2),
            "mid": m.group(4),
            "eol": m.group(5) or b"",
        })
        pos = m.end()
    if len(records) != 3:
        raise ValueError(f"expected 3 quote records, got {len(records)}")
    return {"records": records, "tail": bytes(payload[pos:])}


def build_quote_csv(parsed, str_override=None):
    str_override = str_override or {}
    out = bytearray()
    for i, rec in enumerate(parsed["records"]):
        raw = str_override.get(i, rec["raw"])
        out += b'"' + raw + b'"' + rec["mid"] + rec["eol"]
    out += parsed["tail"]
    return bytes(out)


def extract_sbat_quotes(items, table, archive_name="SBAT_CHR.DAT", prefix="sbat"):
    entries = []
    for ident, payload in items:
        if not payload.startswith(b'"'):
            continue
        parsed = parse_quote_csv(payload)
        for qi, rec in enumerate(parsed["records"]):
            raw = rec["raw"]
            jp, consumed = table.decode(raw, 0, length=len(raw))
            assert consumed == len(raw)
            entries.append({
                "id": f"{prefix}_{ident:04d}_{qi}",
                "file": archive_name,
                "entry": ident,
                "idx": qi,
                "group": "battle_quote",
                "jp": jp,
                "en": "",
                "max": None,
                "status": "todo" if raw else "empty",
                "notes": rec["mid"].decode("ascii"),
            })
    return entries


# ---------------------------------------------------------------------------
# M_ID.DAT map names & SBAT_CHR.DAT memory card title
# ---------------------------------------------------------------------------

def extract_mid_maps(items, table):
    """Extract all 365 map names from M_ID.DAT entries 1..365 offset 4."""
    entries = []
    for ident, payload in items:
        if not (1 <= ident <= 365):
            continue
        nul = payload.find(b"\x00", 4)
        if nul == -1:
            raise ValueError(f"M_ID {ident}: unterminated map name at offset 4")
        raw = bytes(payload[4:nul])
        # Find exact byte capacity up to the next non-zero byte (excluding NUL terminator).
        # Wait: entries 1..365 have a fixed 14-byte name area (offsets 4..17) before header bytes?
        # Compute per-entry next non-zero offset conservatively.
        next_nz = nul + 1
        while next_nz < len(payload) and payload[next_nz] == 0:
            next_nz += 1
        max_bytes = max(len(raw), next_nz - 4 - 1)
        jp, consumed = table.decode(raw, 0, length=len(raw))
        assert consumed == len(raw)
        entries.append({
            "id": f"mid_map_{ident:03d}",
            "entry": ident,
            "off": "0x4",
            "group": "map_name",
            "jp": jp,
            "en": "",
            "max": max_bytes,
            "status": "todo" if raw else "empty",
            "notes": f"orig_len={len(raw)}",
        })
    return entries


def extract_mc_title(items, table):
    """Extract memory-card / PocketStation title from SBAT_CHR.DAT entry 1329."""
    payload = dict(items)[1329]
    assert payload[:4] == b"SC\x11\x06", f"unexpected MC header {payload[:4]!r}"
    field = payload[4:68]
    nul = field.find(b"\x00")
    raw = field if nul == -1 else field[:nul]
    jp, consumed = table.decode(raw, 0, length=len(raw))
    assert consumed == len(raw)
    return [{
        "id": "mc_title_1329",
        "file": "SBAT_CHR.DAT",
        "entry": 1329,
        "off": "0x4",
        "group": "mc_title",
        "jp": jp,
        "en": "",
        "max": 64,
        "status": "todo",
        "notes": "SC\\x11\\x06 PocketStation download title (64-byte SJIS slot)",
    }]


# ---------------------------------------------------------------------------
# SLPS_018.70 (rodata, sdata, fixed-width tables, pointer verification)
# ---------------------------------------------------------------------------

def find_exe_refs(exe):
    """Return (ptrs, lui_refs, gp_refs) mapping target file offset -> reference sites."""
    lo_addr = EXE_BASE + 0x800
    hi_addr = EXE_BASE + len(exe)
    ptrs = collections.defaultdict(list)
    lui_refs = collections.defaultdict(list)
    gp_refs = collections.defaultdict(list)

    for off in range(0x800, len(exe) - 3, 4):
        if FONT_RANGE[0] <= off < FONT_RANGE[1]:
            continue
        w = struct.unpack_from("<I", exe, off)[0]
        if lo_addr <= w < hi_addr:
            ptrs[w - EXE_BASE].append(off)

    insns = struct.unpack_from(f"<{len(exe) // 4}I", exe, 0)
    code_end = EXE_CODE_END // 4
    for i in range(0x800 // 4, code_end):
        w = insns[i]
        op = w >> 26
        if op == 0x0F:  # lui
            rt = (w >> 16) & 0x1F
            imm_hi = (w & 0xFFFF) << 16
            if not (0x80010000 <= (imm_hi + 0x8000) <= 0x80160000):
                continue
            for j in range(i + 1, min(i + 16, code_end)):
                w2 = insns[j]
                op2 = w2 >> 26
                rs2 = (w2 >> 21) & 0x1F
                rt2 = (w2 >> 16) & 0x1F
                if op2 == 0x0F and rt2 == rt:
                    break
                if op2 in (0x09, 0x20, 0x21, 0x23, 0x24, 0x25, 0x28, 0x29, 0x2B) and rs2 == rt:
                    addr = (imm_hi + _s16(w2 & 0xFFFF)) & 0xFFFFFFFF
                    if lo_addr <= addr < hi_addr:
                        lui_refs[addr - EXE_BASE].append((i * 4, j * 4))
                    if op2 == 0x09 and rt2 == rt:
                        break
                elif op2 == 0x0D and rs2 == rt:  # ori
                    addr = (imm_hi | (w2 & 0xFFFF)) & 0xFFFFFFFF
                    if lo_addr <= addr < hi_addr:
                        lui_refs[addr - EXE_BASE].append((i * 4, j * 4))
                    if rt2 == rt:
                        break
        elif op in (0x09, 0x20, 0x21, 0x23, 0x24, 0x25) and ((w >> 21) & 0x1F) == 28:
            addr = (EXE_GP + _s16(w & 0xFFFF)) & 0xFFFFFFFF
            if lo_addr <= addr < hi_addr:
                gp_refs[addr - EXE_BASE].append(i * 4)

    return ptrs, lui_refs, gp_refs


def _decode_lui_ref(exe, lui_off, lo_off):
    w1 = struct.unpack_from("<I", exe, lui_off)[0]
    w2 = struct.unpack_from("<I", exe, lo_off)[0]
    assert (w1 >> 26) == 0x0F, f"not lui at {lui_off:#x}"
    hi = (w1 & 0xFFFF) << 16
    op2 = w2 >> 26
    if op2 == 0x0D:
        return (hi | (w2 & 0xFFFF)) & 0xFFFFFFFF
    return (hi + _s16(w2 & 0xFFFF)) & 0xFFFFFFFF


def _decode_gp_ref(exe, instr_off):
    w = struct.unpack_from("<I", exe, instr_off)[0]
    assert ((w >> 21) & 0x1F) == 28, f"not $gp-rel at {instr_off:#x}"
    return (EXE_GP + _s16(w & 0xFFFF)) & 0xFFFFFFFF


def extract_exe_pool(exe, table, lo, hi, group, ptrs, lui_refs, gp_refs, extra_offs=()):
    """Extract all referenced JP/fullwidth strings in exe[lo:hi] plus optional explicit offsets."""
    targets = set(t for t in (set(ptrs) | set(lui_refs) | set(gp_refs)) if lo <= t < hi)
    targets.update(extra_offs)
    entries = []
    for off in sorted(targets):
        r = read_cstr(exe, off)
        if r is None:
            continue
        raw, dec = r
        if not has_jp_char(dec) and off not in extra_offs:
            continue
        jp, consumed = table.decode(raw, 0, length=len(raw))
        assert consumed == len(raw)
        # In-place byte cap: count trailing NUL bytes up to 4-byte alignment (or next byte).
        nxt = off + len(raw) + 1
        while nxt < hi and exe[nxt] == 0 and (nxt % 4 != 0):
            nxt += 1
        max_bytes = max(len(raw), nxt - off - 1)
        entries.append({
            "id": f"exe_{off:06x}",
            "off": f"{off:#x}",
            "ram": f"{EXE_BASE + off:#x}",
            "group": group,
            "jp": jp,
            "en": "",
            "max": max_bytes,
            "ptrs": [f"{p:#x}" for p in ptrs.get(off, ())],
            "lui_refs": [[f"{a:#x}", f"{b:#x}"] for a, b in lui_refs.get(off, ())],
            "gp_refs": [f"{g:#x}" for g in gp_refs.get(off, ())],
            "status": "todo",
            "notes": "" if (ptrs.get(off) or lui_refs.get(off) or gp_refs.get(off)) else "unreferenced",
        })
    return entries


def extract_exe_tables(exe, table):
    """Extract all fixed-width string tables in SLPS_018.70."""
    entries = []
    for group, start, stride, count, fields in EXE_FIXED_TABLES:
        for idx in range(count):
            base = start + idx * stride
            for sub, rel, cap in fields:
                off = base + rel
                chunk = exe[off:off + cap]
                nul = chunk.find(b"\x00")
                if nul == -1:
                    raise ValueError(f"{group}[{idx}].{sub} @ {off:#x} has no NUL within {cap} bytes")
                raw = bytes(chunk[:nul])
                jp, consumed = table.decode(raw, 0, length=len(raw))
                assert consumed == len(raw)
                entries.append({
                    "id": f"tbl_{group}_{idx:03d}_{sub}",
                    "table": group,
                    "idx": idx,
                    "field": sub,
                    "off": f"{off:#x}",
                    "ram": f"{EXE_BASE + off:#x}",
                    "group": f"tbl_{group}_{sub}" if len(fields) > 1 else f"tbl_{group}",
                    "jp": jp,
                    "en": "",
                    "max": cap - 1,
                    "status": "todo" if raw else "empty",
                    "notes": f"stride={stride:#x} cap={cap}",
                })
    return entries


def verify_exe_refs(exe, entries):
    """Assert every ptr word, lui+lo pair, and $gp-relative ref resolves to entry's RAM address."""
    checked = 0
    for e in entries:
        ram = int(e["ram"], 16)
        for ps in e.get("ptrs", ()):
            p = int(ps, 16)
            got = struct.unpack_from("<I", exe, p)[0]
            assert got == ram, f"{e['id']}: ptr at {p:#x} is {got:#x}, expected {ram:#x}"
            checked += 1
        for a_s, b_s in e.get("lui_refs", ()):
            a, b = int(a_s, 16), int(b_s, 16)
            got = _decode_lui_ref(exe, a, b)
            assert got == ram, f"{e['id']}: lui/lo at {a:#x}/{b:#x} is {got:#x}, expected {ram:#x}"
            checked += 1
        for gs in e.get("gp_refs", ()):
            g = int(gs, 16)
            got = _decode_gp_ref(exe, g)
            assert got == ram, f"{e['id']}: gp ref at {g:#x} is {got:#x}, expected {ram:#x}"
            checked += 1
    return checked


def extract_all(tree=None, table=None):
    """Extract every text source into a dict of filename -> list of entries."""
    tree = Path(tree or (ROOT / "work/disc/tree"))
    table = table or load_table()

    exe = (tree / "SLPS_018.70").read_bytes()
    ptrs, lui_refs, gp_refs = find_exe_refs(exe)
    # Two clean unreferenced rodata strings kept in scope for 100% coverage.
    rodata = extract_exe_pool(
        exe, table, RODATA_RANGE[0], RODATA_RANGE[1], "exe_rodata", ptrs, lui_refs, gp_refs,
        extra_offs=(0x032B8, 0x08888),
    )
    sdata = extract_exe_pool(
        exe, table, SDATA_RANGE[0], SDATA_RANGE[1], "exe_sdata", ptrs, lui_refs, gp_refs,
    )
    tables = extract_exe_tables(exe, table)

    eve_bytes = (tree / "IV_DAT.EVE").read_bytes()
    eve = extract_eve(eve_bytes, table)

    mid_items, _ = mcw.unpack((tree / "M_ID.DAT").read_bytes())
    mid_dict = dict(mid_items)
    mid_maps = extract_mid_maps(mid_items, table)
    mid_desc = extract_desc_csv(mid_dict[900], table, "mid_item", "item_desc")

    mmons_items, _ = mcw.unpack((tree / "M_MONS.DAT").read_bytes())
    mmons_desc = extract_desc_csv(dict(mmons_items)[300], table, "mmons_desc", "monster_desc")

    sbatc_items, _ = mcw.unpack((tree / "SBAT_CHR.DAT").read_bytes())
    sbat_quotes = extract_sbat_quotes(sbatc_items, table, "SBAT_CHR.DAT", "sbat")
    mc_title = extract_mc_title(sbatc_items, table)

    return {
        "exe_rodata.json": rodata,
        "exe_sdata.json": sdata,
        "exe_tables.json": tables,
        "eve_0000_0499.json": [e for e in eve if 0 <= e["block"] < 500],
        "eve_0500_0999.json": [e for e in eve if 500 <= e["block"] < 1000],
        "eve_1000_1500.json": [e for e in eve if 1000 <= e["block"] <= 1500],
        "mid_maps.json": mid_maps,
        "mid_items.json": mid_desc,
        "mmons_desc.json": mmons_desc,
        "sbat_quotes.json": sbat_quotes,
        "mc_title.json": mc_title,
    }


def check_coverage(tree=None, extracted=None, table=None):
    """Verify no unexplained Japanese strings remain outside extracted entries."""
    tree = Path(tree or (ROOT / "work/disc/tree"))
    table = table or load_table()
    if extracted is None:
        extracted = extract_all(tree, table)

    issues = []

    # 1. SLPS_018.70 rodata & sdata: every clean kana/kanji cstring must be covered.
    exe = (tree / "SLPS_018.70").read_bytes()
    for fname, (lo, hi), skip_offs in [
        ("exe_rodata.json", RODATA_RANGE, set()),
        # 0x13E31C is binary float/int bytes that happen to decode as rare kanji + 'd'.
        ("exe_sdata.json", SDATA_RANGE, {0x13E31C}),
    ]:
        covered = set()
        for e in extracted[fname]:
            off = int(e["off"], 16)
            n = len(table.encode(e["jp"]))
            covered.update(range(off, off + n + 1))
        i = lo
        while i < hi:
            if i in covered or exe[i] == 0:
                i += 1
                continue
            r = read_cstr(exe, i)
            if r and len(r[0]) >= 4 and has_kana_or_kanji(r[1]) and i not in skip_offs and (i - 1) not in covered:
                issues.append(f"uncovered {fname} @ {i:#x}: {r[1]!r}")
                i += len(r[0]) + 1
                continue
            i += 1

    # 2. IV_DAT.EVE blocks 1501..2499 must contain no Japanese runs before filler.
    eve = (tree / "IV_DAT.EVE").read_bytes()
    for b in range(EVE_EVENT_COUNT, EVE_TOTAL_BLOCKS):
        blk = eve[b * EVE_BLOCK_SIZE:(b + 1) * EVE_BLOCK_SIZE]
        fend, _ = eve_filler_split(blk)
        body = blk[:fend]
        # Scan for >=3 consecutive wide chars with >=2 kana.
        i = 0
        while i < len(body) - 5:
            if is_sjis_wide(body, i):
                j, kana = i, 0
                while j < len(body) - 1 and is_sjis_wide(body, j):
                    c = (body[j] << 8) | body[j + 1]
                    if 0x829F <= c <= 0x82F1 or 0x8340 <= c <= 0x8396:
                        kana += 1
                    j += 2
                if j - i >= 6 and kana >= 2:
                    issues.append(f"IV_DAT block {b} unexpected JP @ {i:#x}")
                    break
                i = max(j, i + 1)
            else:
                i += 1

    # 3. Verify all fixed-table counts and record counts match expected totals.
    assert len(extracted["mid_maps.json"]) == 365
    assert len(extracted["mid_items.json"]) == 97
    assert len(extracted["mmons_desc.json"]) == 181
    assert len(extracted["sbat_quotes.json"]) == 148 * 3
    assert len(extracted["mc_title.json"]) == 1
    expected_tbl = sum(count * len(fields) for _, _, _, count, fields in EXE_FIXED_TABLES)
    assert len(extracted["exe_tables.json"]) == expected_tbl

    return issues
