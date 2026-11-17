#!/usr/bin/env python3
"""pochoasm: assembler two-pass para Espino (RV32E), Proyecto 4.

Sale del assembler del Proyecto 3 (ref_p3/tools/assembler.py). Uso:

    python3 tools/pochoasm.py sw/trade.s -o sw/trade.hex [-D NOMBRE=valor]
                              [--symbols f.sym] [--listing f.lst] [--max-words 512]

Que soporta:
  * RV32E base completo (sin fence/ecall/csr): lui auipc jal jalr, branches,
    loads/stores de byte/half/word, ops con inmediato y registro, shifts.
  * mul (RV32M, opcode 0x33 funct7=1) para la variante con multiplicador.
  * custom-0 (opcode 0x0B): ver CUSTOM0 mas abajo.
  * pseudo: li la mv not neg nop j jr ret call beqz bnez bltz bgez blez bgtz
    bgt ble bgtu bleu seqz snez. Ojo: call es un solo "jal ra" (GNU usa auipc+jalr),
    con 2 KB de RAM siempre alcanza. li usa 1 instruccion si cabe en 12 bits.
  * directivas: .equ .word .space/.zero .align .if/.else/.endif
    (las demas tipicas se ignoran).
  * -D NOMBRE=valor pisa un .equ, o lo define si no existe en el fuente
    (sirve para elegir la variante con .if USE_EMA ... .endif).
  * los inmediatos son expresiones: numeros, .equ y etiquetas, con + - * / % << >> & |.
    Como la RAM es de 2 KB, "lw x5, var(x0)" sirve para cualquier variable.

Salida: un word de 32 bits en hex por linea ($readmemh).
"""
from __future__ import annotations

import argparse
import ast
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

DEFAULT_MAX_WORDS = 512

ABI = {
    "zero": 0, "ra": 1, "sp": 2, "gp": 3, "tp": 4, "t0": 5, "t1": 6, "t2": 7,
    "s0": 8, "fp": 8, "s1": 9, "a0": 10, "a1": 11, "a2": 12, "a3": 13, "a4": 14, "a5": 15,
}
MEM_RE = re.compile(r"^(.*)\(\s*([A-Za-z0-9]+)\s*\)$")

# instrucciones reales: mnemonico -> (formato, opcode, funct3, funct7)
R_OPS = {
    "add": (0, 0x00), "sub": (0, 0x20), "sll": (1, 0x00), "slt": (2, 0x00),
    "sltu": (3, 0x00), "xor": (4, 0x00), "srl": (5, 0x00), "sra": (5, 0x20),
    "or": (6, 0x00), "and": (7, 0x00),
    "mul": (0, 0x01),
}
I_OPS = {"addi": 0, "slti": 2, "sltiu": 3, "xori": 4, "ori": 6, "andi": 7}
SH_OPS = {"slli": (1, 0x00), "srli": (5, 0x00), "srai": (5, 0x20)}
LOADS = {"lb": 0, "lh": 1, "lw": 2, "lbu": 4, "lhu": 5}
STORES = {"sb": 0, "sh": 1, "sw": 2}
BRANCHES = {"beq": 0, "bne": 1, "blt": 4, "bge": 5, "bltu": 6, "bgeu": 7}

# custom-0 (opcode 0x0B), formato R. mnemonico -> (funct3, funct7)
# ema  rd, rs1, rs2 : rd = rs1 + ((rs2 - rs1) >>> K)   (K en funct7[4:0])
# Para usarla se escribe "emaK rd, rs1, rs2" con K = 1..15, ej: ema4.
CUSTOM0 = {f"ema{k}": (0, k) for k in range(1, 16)}

PSEUDO = {"li", "la", "mv", "not", "neg", "nop", "j", "jr", "ret", "call",
          "beqz", "bnez", "bltz", "bgez", "blez", "bgtz",
          "bgt", "ble", "bgtu", "bleu", "seqz", "snez"}
REAL = (set(R_OPS) | set(I_OPS) | set(SH_OPS) | set(LOADS) | set(STORES) | set(BRANCHES)
        | set(CUSTOM0) | {"lui", "auipc", "jal", "jalr"})
IGNORED_DIRECTIVES = {".section", ".text", ".data", ".bss", ".global", ".globl",
                      ".type", ".size", ".option", ".file"}


class AssemblerError(Exception):
    pass


@dataclass
class Item:
    """Una palabra de la imagen: instruccion o dato."""
    line_no: int
    source: str
    pc: int
    mnemonic: str          # ".word" para datos
    operands: List[str]
    consts: Dict[str, int] = field(default_factory=dict)


def parse_number(value: str) -> Optional[int]:
    value = value.strip().replace("_", "")
    try:
        return int(value, 0)
    except ValueError:
        if re.fullmatch(r"'.'", value):
            return ord(value[1])
        return None


_BINOPS = {
    ast.Add: lambda a, b: a + b,
    ast.Sub: lambda a, b: a - b,
    ast.Mult: lambda a, b: a * b,
    ast.Div: lambda a, b: int(a / b),     # division truncada como en C
    ast.FloorDiv: lambda a, b: a // b,
    ast.Mod: lambda a, b: a % b,
    ast.LShift: lambda a, b: a << b,
    ast.RShift: lambda a, b: a >> b,
    ast.BitAnd: lambda a, b: a & b,
    ast.BitOr: lambda a, b: a | b,
    ast.BitXor: lambda a, b: a ^ b,
}


def eval_expr(text: str, names: Dict[str, int], ctx: str) -> int:
    text = text.strip()
    if not text:
        raise AssemblerError(f"{ctx}: expresion vacia")
    n = parse_number(text)
    if n is not None:
        return n
    try:
        tree = ast.parse(text, mode="eval")
    except SyntaxError as exc:
        raise AssemblerError(f"{ctx}: expresion invalida {text!r}") from exc

    def ev(node: ast.AST) -> int:
        if isinstance(node, ast.Expression):
            return ev(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, int):
            return node.value
        if isinstance(node, ast.Name):
            if node.id not in names:
                raise AssemblerError(f"{ctx}: simbolo no definido {node.id!r}")
            return names[node.id]
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd, ast.Invert)):
            v = ev(node.operand)
            return -v if isinstance(node.op, ast.USub) else (~v if isinstance(node.op, ast.Invert) else v)
        if isinstance(node, ast.BinOp) and type(node.op) in _BINOPS:
            return _BINOPS[type(node.op)](ev(node.left), ev(node.right))
        raise AssemblerError(f"{ctx}: expresion no soportada {text!r}")

    return ev(tree)


def split_li(value: int) -> Tuple[int, int]:
    """Parte una constante de 32 bits en (imm20 de lui, imm12 de addi)."""
    value &= 0xFFFFFFFF
    lo = value & 0xFFF
    if lo >= 0x800:
        lo -= 0x1000
    hi = ((value - lo) >> 12) & 0xFFFFF
    return hi, lo


def fits(v: int, bits: int) -> bool:
    return -(1 << (bits - 1)) <= v < (1 << (bits - 1))


def parse_reg(tok: str, ctx: str) -> int:
    t = tok.strip().lower()
    if t in ABI:
        return ABI[t]
    m = re.fullmatch(r"x(\d+)", t)
    if not m:
        raise AssemblerError(f"{ctx}: se esperaba registro, llego {tok!r}")
    r = int(m.group(1))
    if r > 15:
        raise AssemblerError(f"{ctx}: x{r} no existe en RV32E (x0..x15)")
    return r


def enc_r(op: int, rd: int, f3: int, rs1: int, rs2: int, f7: int) -> int:
    return (f7 << 25) | (rs2 << 20) | (rs1 << 15) | (f3 << 12) | (rd << 7) | op


def enc_i(op: int, rd: int, f3: int, rs1: int, imm: int, ctx: str) -> int:
    if not fits(imm, 12):
        raise AssemblerError(f"{ctx}: inmediato {imm} no cabe en 12 bits con signo")
    return ((imm & 0xFFF) << 20) | (rs1 << 15) | (f3 << 12) | (rd << 7) | op


def enc_s(rs2: int, rs1: int, imm: int, f3: int, ctx: str) -> int:
    if not fits(imm, 12):
        raise AssemblerError(f"{ctx}: offset {imm} no cabe en 12 bits con signo")
    u = imm & 0xFFF
    return ((u >> 5) << 25) | (rs2 << 20) | (rs1 << 15) | (f3 << 12) | ((u & 0x1F) << 7) | 0x23


def enc_b(rs1: int, rs2: int, off: int, f3: int, ctx: str) -> int:
    if off & 1 or not -4096 <= off <= 4094:
        raise AssemblerError(f"{ctx}: offset de branch invalido {off}")
    u = off & 0x1FFF
    return (((u >> 12) & 1) << 31) | (((u >> 5) & 0x3F) << 25) | (rs2 << 20) | (rs1 << 15) \
        | (f3 << 12) | (((u >> 1) & 0xF) << 8) | (((u >> 11) & 1) << 7) | 0x63


def enc_u(op: int, rd: int, imm: int, ctx: str) -> int:
    if not -(1 << 19) <= imm <= (1 << 20) - 1:
        raise AssemblerError(f"{ctx}: inmediato {imm} no cabe en 20 bits")
    return ((imm & 0xFFFFF) << 12) | (rd << 7) | op


def enc_j(rd: int, off: int, ctx: str) -> int:
    if off & 1 or not -(1 << 20) <= off <= (1 << 20) - 2:
        raise AssemblerError(f"{ctx}: offset de jal invalido {off}")
    u = off & 0x1FFFFF
    return (((u >> 20) & 1) << 31) | (((u >> 1) & 0x3FF) << 21) | (((u >> 11) & 1) << 20) \
        | (((u >> 12) & 0xFF) << 12) | (rd << 7) | 0x6F


def split_operands(text: str) -> List[str]:
    return [p.strip() for p in text.split(",")] if text.strip() else []


def strip_comment(line: str) -> str:
    return line.split("#", 1)[0].split(";", 1)[0].split("//", 1)[0].strip()


def expand(m: str, o: List[str], consts: Dict[str, int], ctx: str) -> List[Tuple[str, List[str]]]:
    """Expande pseudo-instrucciones. Devuelve lista de (mnemonico, operandos)."""
    def need(n):
        if len(o) != n:
            raise AssemblerError(f"{ctx}: se esperaban {n} operandos, llegaron {len(o)}")
    if m == "li":
        need(2)
        v = eval_expr(o[1], consts, ctx)   # solo .equ: tiene que conocerse en la pasada 1
        if not -(1 << 31) <= v <= 0xFFFFFFFF:
            raise AssemblerError(f"{ctx}: {v} no cabe en 32 bits")
        sv = v - (1 << 32) if v >= (1 << 31) else v
        if fits(sv, 12):
            return [("addi", [o[0], "x0", str(sv)])]
        hi, lo = split_li(v)
        if lo == 0:
            return [("lui", [o[0], str(hi)])]
        return [("lui", [o[0], str(hi)]), ("addi", [o[0], o[0], str(lo)])]
    if m == "la":
        need(2)  # siempre 2 palabras, la direccion se resuelve en la pasada 2
        return [("lui", [o[0], f"%hi({o[1]})"]), ("addi", [o[0], o[0], f"%lo({o[1]})"])]
    if m == "mv":
        need(2); return [("addi", [o[0], o[1], "0"])]
    if m == "not":
        need(2); return [("xori", [o[0], o[1], "-1"])]
    if m == "neg":
        need(2); return [("sub", [o[0], "x0", o[1]])]
    if m == "seqz":
        need(2); return [("sltiu", [o[0], o[1], "1"])]
    if m == "snez":
        need(2); return [("sltu", [o[0], "x0", o[1]])]
    if m == "nop":
        need(0); return [("addi", ["x0", "x0", "0"])]
    if m == "j":
        need(1); return [("jal", ["x0", o[0]])]
    if m == "jr":
        need(1); return [("jalr", ["x0", f"0({o[0]})"])]
    if m == "ret":
        need(0); return [("jalr", ["x0", "0(x1)"])]
    if m == "call":
        need(1); return [("jal", ["x1", o[0]])]
    if m in ("beqz", "bnez", "bltz", "bgez"):
        need(2); return [({"beqz": "beq", "bnez": "bne", "bltz": "blt", "bgez": "bge"}[m], [o[0], "x0", o[1]])]
    if m == "blez":
        need(2); return [("bge", ["x0", o[0], o[1]])]
    if m == "bgtz":
        need(2); return [("blt", ["x0", o[0], o[1]])]
    if m in ("bgt", "ble", "bgtu", "bleu"):
        need(3)
        real = {"bgt": "blt", "ble": "bge", "bgtu": "bltu", "bleu": "bgeu"}[m]
        return [(real, [o[1], o[0], o[2]])]
    return [(m, o)]


def parse_source(source: str, defines: Optional[Dict[str, str]] = None) -> Tuple[List[Item], Dict[str, int], Dict[str, int]]:
    items: List[Item] = []
    labels: Dict[str, int] = {}
    consts: Dict[str, int] = {}
    overrides = dict(defines or {})
    # los -D quedan definidos desde el principio (un .equ con el mismo nombre usa el -D)
    for k, v in overrides.items():
        consts[k] = eval_expr(v, {}, f"-D {k}")
    cond = []   # pila de (activo, ya_se_tomo_una_rama)
    pc = 0
    for line_no, raw in enumerate(source.splitlines(), start=1):
        text = strip_comment(raw)
        if not text:
            continue
        low = text.lower()
        head0 = low.split(None, 1)[0]
        if head0 in (".if", ".else", ".endif"):
            activo_afuera = all(c[0] for c in cond)
            if head0 == ".if":
                v = bool(eval_expr(text.split(None, 1)[1], consts, f"linea {line_no} (.if)")) if activo_afuera else False
                cond.append([v, v])
            elif not cond:
                raise AssemblerError(f"linea {line_no}: {head0} sin .if")
            elif head0 == ".else":
                cond[-1][0] = not cond[-1][1]
                cond[-1][1] = True
            else:
                cond.pop()
            continue
        if not all(c[0] for c in cond):
            continue
        while ":" in text:
            left, right = text.split(":", 1)
            lab = left.strip()
            if not re.fullmatch(r"[A-Za-z_.$][\w.$]*", lab):
                break
            if lab in labels:
                raise AssemblerError(f"linea {line_no}: etiqueta repetida {lab!r}")
            labels[lab] = pc
            text = right.strip()
        if not text:
            continue
        ctx = f"linea {line_no}"
        parts = text.split(None, 1)
        head = parts[0].lower()
        rest = parts[1] if len(parts) > 1 else ""
        if head.startswith("."):
            if head == ".equ" or head == ".set":
                name, _, expr = rest.partition(",")
                name = name.strip()
                if not re.fullmatch(r"[A-Za-z_]\w*", name) or not expr.strip():
                    raise AssemblerError(f"{ctx}: se esperaba '.equ NOMBRE, valor'")
                if name in overrides:
                    expr = overrides[name]
                consts[name] = eval_expr(expr, consts, f"{ctx} (.equ {name})")
            elif head == ".word":
                for e in split_operands(rest):
                    items.append(Item(line_no, raw.rstrip(), pc, ".word", [e], dict(consts)))
                    pc += 4
            elif head in (".space", ".zero", ".skip"):
                n = eval_expr(rest, consts, ctx)
                if n < 0 or n % 4:
                    raise AssemblerError(f"{ctx}: {head} tiene que ser multiplo de 4 bytes")
                for _ in range(n // 4):
                    items.append(Item(line_no, raw.rstrip(), pc, ".word", ["0"], {}))
                    pc += 4
            elif head in (".align", ".p2align"):
                al = 1 << eval_expr(rest, consts, ctx)
                while pc % al:
                    items.append(Item(line_no, raw.rstrip(), pc, ".word", ["0"], {}))
                    pc += 4
            elif head in IGNORED_DIRECTIVES:
                pass
            else:
                raise AssemblerError(f"{ctx}: directiva no soportada {head!r}")
            continue
        if head not in REAL | PSEUDO:
            raise AssemblerError(f"{ctx}: instruccion no soportada {head!r}")
        for m, ops in expand(head, split_operands(rest), consts, f"{ctx} ({head})"):
            items.append(Item(line_no, raw.rstrip(), pc, m, ops, dict(consts)))
            pc += 4
    if cond:
        raise AssemblerError("falta .endif")
    return items, labels, consts


def encode(it: Item, labels: Dict[str, int]) -> int:
    m, o = it.mnemonic, it.operands
    ctx = f"linea {it.line_no} ({m})"
    names = {**it.consts, **labels}

    def val(tok: str) -> int:
        t = tok.strip()
        hm = re.fullmatch(r"%(hi|lo)\((.+)\)", t)
        if hm:
            hi, lo = split_li(eval_expr(hm.group(2), names, ctx))
            return hi if hm.group(1) == "hi" else lo
        return eval_expr(t, names, ctx)

    def need(n):
        if len(o) != n:
            raise AssemblerError(f"{ctx}: se esperaban {n} operandos, llegaron {len(o)}")

    def mem(tok: str) -> Tuple[int, int]:
        mm = MEM_RE.fullmatch(tok.strip())
        if not mm:
            raise AssemblerError(f"{ctx}: se esperaba offset(reg), llego {tok!r}")
        off = val(mm.group(1)) if mm.group(1).strip() else 0
        return off, parse_reg(mm.group(2), ctx)

    if m == ".word":
        return val(o[0]) & 0xFFFFFFFF
    if m in R_OPS:
        need(3)
        f3, f7 = R_OPS[m]
        return enc_r(0x33, parse_reg(o[0], ctx), f3, parse_reg(o[1], ctx), parse_reg(o[2], ctx), f7)
    if m in CUSTOM0:
        need(3)
        f3, f7 = CUSTOM0[m]
        return enc_r(0x0B, parse_reg(o[0], ctx), f3, parse_reg(o[1], ctx), parse_reg(o[2], ctx), f7)
    if m in I_OPS:
        need(3)
        return enc_i(0x13, parse_reg(o[0], ctx), I_OPS[m], parse_reg(o[1], ctx), val(o[2]), ctx)
    if m in SH_OPS:
        need(3)
        sh = val(o[2])
        if not 0 <= sh <= 31:
            raise AssemblerError(f"{ctx}: shamt {sh} fuera de 0..31")
        f3, f7 = SH_OPS[m]
        return enc_r(0x13, parse_reg(o[0], ctx), f3, parse_reg(o[1], ctx), sh, f7)
    if m in LOADS:
        need(2)
        off, rs1 = mem(o[1])
        return enc_i(0x03, parse_reg(o[0], ctx), LOADS[m], rs1, off, ctx)
    if m in STORES:
        need(2)
        off, rs1 = mem(o[1])
        return enc_s(parse_reg(o[0], ctx), rs1, off, STORES[m], ctx)
    if m in BRANCHES:
        need(3)
        return enc_b(parse_reg(o[0], ctx), parse_reg(o[1], ctx), val(o[2]) - it.pc, BRANCHES[m], ctx)
    if m == "jal":
        if len(o) == 1:
            o = ["x1", o[0]]
        need(2)
        return enc_j(parse_reg(o[0], ctx), val(o[1]) - it.pc, ctx)
    if m == "jalr":
        if len(o) == 3:
            off, rs1 = val(o[2]), parse_reg(o[1], ctx)
        elif len(o) == 2 and "(" in o[1]:
            off, rs1 = mem(o[1])
        elif len(o) == 1:
            o = ["x1", o[0]]
            off, rs1 = 0, parse_reg(o[1], ctx)
        else:
            raise AssemblerError(f"{ctx}: formato de jalr invalido")
        return enc_i(0x67, parse_reg(o[0], ctx), 0, rs1, off, ctx)
    if m in ("lui", "auipc"):
        need(2)
        return enc_u(0x37 if m == "lui" else 0x17, parse_reg(o[0], ctx), val(o[1]), ctx)
    raise AssemblerError(f"{ctx}: no hay encoder")


def assemble(source: str, defines: Optional[Dict[str, str]] = None):
    items, labels, consts = parse_source(source, defines)
    words = []
    for it in items:
        try:
            words.append(encode(it, labels))
        except AssemblerError as exc:
            raise AssemblerError(f"{exc}\n  fuente: {it.source.strip()}") from exc
    return words, labels, items


def assemble_text(source: str, defines: Optional[Dict[str, str]] = None):
    words, labels, _ = assemble(source, defines)
    return words, labels


def listing(words: List[int], items: List[Item], labels: Dict[str, int]) -> str:
    by_pc: Dict[int, List[str]] = {}
    for name, a in labels.items():
        by_pc.setdefault(a, []).append(name)
    out = []
    last_line = None
    for w, it in zip(words, items):
        for name in sorted(by_pc.get(it.pc, [])):
            out.append(f"{name}:")
        txt = f"{it.mnemonic} {', '.join(it.operands)}".strip()
        src = it.source.strip() if it.line_no != last_line else ""
        out.append(f"{it.pc:04x}  {w:08x}  {txt:<34} {('# ' + src) if src else ''}".rstrip())
        last_line = it.line_no
    return "\n".join(out) + "\n"


def escribir(path: Path, texto: str) -> None:
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(texto)


def parse_define(text: str) -> Tuple[str, str]:
    name, sep, value = text.partition("=")
    if not name.strip():
        raise argparse.ArgumentTypeError(f"se esperaba NOMBRE=valor, llego {text!r}")
    return name.strip(), (value.strip() if sep else "1")


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source", type=Path)
    ap.add_argument("-o", "--output", type=Path, required=True)
    ap.add_argument("--symbols", type=Path)
    ap.add_argument("--listing", type=Path)
    ap.add_argument("-D", dest="defines", action="append", type=parse_define, default=[], metavar="NOMBRE=valor")
    ap.add_argument("--max-words", type=int, default=DEFAULT_MAX_WORDS)
    a = ap.parse_args(argv)
    try:
        words, labels, items = assemble(a.source.read_text(encoding="utf-8"), dict(a.defines))
        if len(words) > a.max_words:
            raise AssemblerError(f"la imagen tiene {len(words)} palabras y la RAM tiene {a.max_words}")
        a.output.parent.mkdir(parents=True, exist_ok=True)
        # siempre con fin de linea LF, para que el .hex salga igual en Windows y Linux
        escribir(a.output, "".join(f"{w:08x}\n" for w in words))
        if a.symbols:
            escribir(a.symbols, "".join(f"0x{v:08x} {k}\n" for k, v in sorted(labels.items(), key=lambda kv: kv[1])))
        if a.listing:
            escribir(a.listing, listing(words, items, labels))
        print(f"{a.source}: {len(words)} palabras ({4 * len(words)} B de {4 * a.max_words}) -> {a.output}")
        return 0
    except (OSError, AssemblerError) as exc:
        print(f"pochoasm: error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
