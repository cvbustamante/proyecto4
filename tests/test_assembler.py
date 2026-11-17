"""Tests de tools/pochoasm.py.

python3 -m unittest discover -s tests -v

Si encuentra GNU as para RISC-V (riscv64-unknown-elf-as, riscv-none-elf-as o la
variable RISCV_PREFIX), compara bit a bit todas las instrucciones contra GNU as con
-march=rv32em -mabi=ilp32e. Si no lo encuentra, ese test se salta y quedan los de
codificaciones conocidas (sacadas del spec y verificadas a mano).
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import pochoasm as P


def asm(src, defines=None):
    return P.assemble_text(src, defines)[0]


def buscar_gnu():
    pre = os.environ.get("RISCV_PREFIX")
    cands = ([pre] if pre else []) + ["riscv64-unknown-elf-", "riscv-none-elf-", "riscv32-unknown-elf-"]
    extra = [str(Path.home() / "xpack-riscv-none-elf-gcc-14.2.0-3" / "bin")]
    for c in cands:
        for d in [None] + extra:
            a = shutil.which(c + "as", path=d)
            o = shutil.which(c + "objcopy", path=d)
            l = shutil.which(c + "ld", path=d)
            if a and o and l:
                return a, o, l
    return None


# todas las instrucciones que soporta pochoasm (sin pseudo), en sintaxis que GNU as acepta
TODAS = """
    lui  x1, 0x12345
    auipc x2, 0xfffff
    jal  x1, fin
    jalr x3, 12(x4)
    beq  x1, x2, fin
    bne  x3, x4, fin
    blt  x5, x6, ini
    bge  x7, x8, ini
    bltu x9, x10, fin
    bgeu x11, x12, ini
ini:
    lb   x1, -1(x2)
    lh   x3, 2(x4)
    lw   x5, 2047(x6)
    lbu  x7, -2048(x8)
    lhu  x9, 10(x10)
    sb   x11, 1(x12)
    sh   x13, -2(x14)
    sw   x15, 64(x0)
    addi x1, x2, -1
    slti x3, x4, 5
    sltiu x5, x6, 1
    xori x7, x8, -1
    ori  x9, x10, 0x7ff
    andi x11, x12, 0xf0
    slli x13, x14, 31
    srli x15, x1, 7
    srai x2, x3, 4
    add  x1, x2, x3
    sub  x4, x5, x6
    sll  x7, x8, x9
    slt  x10, x11, x12
    sltu x13, x14, x15
    xor  x1, x3, x5
    srl  x2, x4, x6
    sra  x7, x9, x11
    or   x8, x10, x12
    and  x13, x14, x15
    mul  x1, x2, x3
fin:
    addi x0, x0, 0
"""

PSEUDO = """
    li   x1, 0x12345678
    li   x2, -1
    li   x3, 0x80000000
    li   x4, 2047
    li   x5, -2048
    li   x6, 0x7ff000
    mv   x7, x8
    not  x9, x10
    neg  x11, x12
    seqz x13, x14
    snez x15, x1
    nop
    beqz x1, aca
    bnez x2, aca
    bltz x3, aca
    bgez x4, aca
    blez x5, aca
    bgtz x6, aca
    bgt  x7, x8, aca
    ble  x9, x10, aca
    bgtu x11, x12, aca
    bleu x13, x14, aca
    j    aca
    jr   x5
    ret
aca:
    nop
"""
# call no esta en PSEUDO: GNU lo arma como auipc+jalr (2 palabras) y nosotros como un
# solo "jal ra" porque con 2 KB de RAM siempre alcanza (ver test_call).


class TestConocidas(unittest.TestCase):
    def test_codificaciones(self):
        casos = {
            "addi x1, x0, 1": 0x00100093,
            "lui x2, 0x80000": 0x80000137,
            "lw x1, 0(x2)": 0x00012083,
            "sw x1, 0(x2)": 0x00112023,
            "jal x0, 0": 0x0000006F,
            "bne x1, x0, -4": 0xFE009EE3,
            "add x1, x2, x3": 0x003100B3,
            "sub x1, x2, x3": 0x403100B3,
            "srai x2, x3, 4": 0x4041D113,
            "slli x1, x1, 3": 0x00309093,
            "or x8, x10, x12": 0x00C56433,
            "sltu x13, x14, x15": 0x00F736B3,
            "lh x11, 6(x0)": 0x00601583,
            "lbu x5, 1(x6)": 0x00134283,
            "sb x9, 1(x0)": 0x009000A3,
            "jalr x0, 0(x1)": 0x00008067,
            "auipc x5, 1": 0x00001297,
            "mul x1, x2, x3": 0x023100B3,
        }
        for src, esperado in casos.items():
            with self.subTest(src=src):
                self.assertEqual(asm(src), [esperado])

    def test_custom0_ema(self):
        # emaK rd, rs1, rs2: opcode 0x0B, funct3 0, funct7 = K
        self.assertEqual(asm("ema4 x4, x4, x10"), [(4 << 25) | (10 << 20) | (4 << 15) | (4 << 7) | 0x0B])
        self.assertEqual(asm("ema7 x5, x5, x10"), [(7 << 25) | (10 << 20) | (5 << 15) | (5 << 7) | 0x0B])

    def test_abi_y_x(self):
        self.assertEqual(asm("add a0, sp, ra"), asm("add x10, x2, x1"))

    def test_rv32e_sin_x16(self):
        with self.assertRaises(P.AssemblerError):
            asm("add x16, x1, x2")

    def test_inmediato_fuera_de_rango(self):
        with self.assertRaises(P.AssemblerError):
            asm("addi x1, x0, 2048")


class TestPseudoYDirectivas(unittest.TestCase):
    def test_li(self):
        self.assertEqual(asm("li x1, 5"), asm("addi x1, x0, 5"))
        self.assertEqual(asm("li x1, -1"), asm("addi x1, x0, -1"))
        self.assertEqual(asm("li x1, 0x20000000"), asm("lui x1, 0x20000"))
        self.assertEqual(asm("li x1, 0x12345678"), asm("lui x1, 0x12345\naddi x1, x1, 0x678"))
        self.assertEqual(asm("li x1, 0x80010000"), asm("lui x1, 0x80010"))
        # parte baja >= 0x800: lui se corrige en 1
        self.assertEqual(asm("li x1, 0x00000800"), asm("lui x1, 1\naddi x1, x1, -2048"))

    def test_pseudo(self):
        self.assertEqual(asm("mv x1, x2"), asm("addi x1, x2, 0"))
        self.assertEqual(asm("nop"), [0x00000013])
        self.assertEqual(asm("ret"), [0x00008067])
        self.assertEqual(asm("x: beqz x3, x"), asm("y: beq x3, x0, y"))
        self.assertEqual(asm("x: bgt x1, x2, x"), asm("y: blt x2, x1, y"))
        self.assertEqual(asm("x: ble x1, x2, x"), asm("y: bge x2, x1, y"))
        self.assertEqual(asm("snez x1, x2"), asm("sltu x1, x0, x2"))

    def test_call(self):
        self.assertEqual(asm("call f\nf: ret"), asm("jal x1, f\nf: jalr x0, 0(x1)"))

    def test_datos_y_etiquetas(self):
        src = "lw x1, v(x0)\nsw x1, v+4(x0)\nj fin\n.align 4\nv: .word 7, -1\n.space 8\nfin: nop\n"
        w = asm(src)
        self.assertEqual(w[0], asm("lw x1, 16(x0)")[0])
        self.assertEqual(w[1], asm("sw x1, 20(x0)")[0])
        self.assertEqual(w[3], 0)                 # relleno del .align 4
        self.assertEqual(w[4:6], [7, 0xFFFFFFFF])
        self.assertEqual(w[6:8], [0, 0])
        self.assertEqual(len(w), 9)

    def test_la(self):
        w = asm("la x5, v\n.word 0\nv: .word 1")
        self.assertEqual(w[:2], asm("lui x5, 0\naddi x5, x5, 12"))

    def test_equ_y_define(self):
        src = ".equ K, 3\naddi x1, x0, K*2\n"
        self.assertEqual(asm(src), asm("addi x1, x0, 6"))
        self.assertEqual(asm(src, {"K": "10"}), asm("addi x1, x0, 20"))

    def test_if(self):
        src = ".equ USE, 0\n.if USE\naddi x1, x0, 1\n.else\naddi x1, x0, 2\n.endif\n.if 0\n.if 1\nnop\n.endif\n.endif\n"
        self.assertEqual(asm(src), asm("addi x1, x0, 2"))
        self.assertEqual(asm(src, {"USE": "1"}), asm("addi x1, x0, 1"))
        with self.assertRaises(P.AssemblerError):
            asm(".if 1\nnop\n")

    def test_max_words(self):
        with tempfile.TemporaryDirectory() as d:
            s = Path(d) / "a.s"
            s.write_text(".space 2052\n")
            self.assertEqual(P.main([str(s), "-o", str(Path(d) / "a.hex")]), 1)
            s.write_text(".space 2048\n")
            self.assertEqual(P.main([str(s), "-o", str(Path(d) / "a.hex")]), 0)

    def test_listing(self):
        w, labels, items = P.assemble("ini: addi x1, x0, 1\nj ini\n")
        lst = P.listing(w, items, labels)
        self.assertIn("ini:", lst)
        self.assertIn("0004  ffdff06f", lst)


class TestTrade(unittest.TestCase):
    def test_variantes_caben(self):
        src = (ROOT / "sw" / "trade.s").read_text()
        for d in ({"USE_SHIFT": "0", "USE_EMA": "0"}, {"USE_SHIFT": "1", "USE_EMA": "0"}, {"USE_SHIFT": "0", "USE_EMA": "1"}):
            with self.subTest(d=d):
                w = asm(src, d)
                self.assertLessEqual(len(w), 512)

    def test_echo(self):
        asm((ROOT / "sw" / "echo.s").read_text())


@unittest.skipUnless(buscar_gnu(), "no hay GNU as para RISC-V")
class TestContraGNU(unittest.TestCase):
    def gnu(self, src):
        a, o, l = buscar_gnu()
        with tempfile.TemporaryDirectory() as d:
            s = Path(d) / "t.s"
            s.write_text(".option norelax\n.text\n" + src)
            subprocess.run([a, "-march=rv32em", "-mabi=ilp32e", "-o", str(Path(d) / "t.o"), str(s)], check=True)
            # igual que el Makefile de sw/ del repo base
            subprocess.run([l, "-m", "elf32lriscv", "-Ttext=0x0", "--no-relax", "-o", str(Path(d) / "t.elf"),
                            str(Path(d) / "t.o")], check=True, capture_output=True)
            subprocess.run([o, "-O", "binary", "-j", ".text", str(Path(d) / "t.elf"), str(Path(d) / "t.bin")], check=True)
            b = (Path(d) / "t.bin").read_bytes()
        return [int.from_bytes(b[i:i + 4], "little") for i in range(0, len(b), 4)]

    def test_todas_las_instrucciones(self):
        mio, gnu = asm(TODAS), self.gnu(TODAS)
        self.assertEqual(len(mio), len(gnu))
        for i, (a, b) in enumerate(zip(mio, gnu)):
            self.assertEqual(a, b, f"palabra {i}: pochoasm {a:08x} gnu {b:08x}")

    def test_pseudo(self):
        self.assertEqual(asm(PSEUDO), self.gnu(PSEUDO))

    def test_custom0(self):
        self.assertEqual(asm("ema4 x4, x4, x10\nema7 x5, x5, x10"),
                         self.gnu(".insn r 0x0B, 0, 4, x4, x4, x10\n.insn r 0x0B, 0, 7, x5, x5, x10\n"))

    def test_trade_completo(self):
        # trade.s completo en las variantes que GNU as conoce (sw y shift; ema es custom).
        # GNU as no tiene -D, asi que se cambian los .equ USE_* del fuente por los de la variante.
        for d in ({"USE_SHIFT": "0", "USE_EMA": "0"}, {"USE_SHIFT": "1", "USE_EMA": "0"}):
            src = (ROOT / "sw" / "trade.s").read_text()
            mio = asm(src, d)
            sin_equ = re.sub(r"\n\s*\.equ USE_(SHIFT|EMA), \d+", "\n", src)
            gsrc = "".join(f".equ {k}, {v}\n" for k, v in d.items()) + sin_equ
            # GNU usa .if/.else/.endif igual; para usar una etiqueta como offset pide
            # %lo(etiqueta), que es lo mismo porque todo esta bajo 2 KB
            gsrc = re.sub(r"([A-Za-z_]\w*(?:\+\d+)?)\(x0\)", r"%lo(\1)(x0)", gsrc)
            self.assertEqual(mio, self.gnu(gsrc), f"trade.s con {d}")


if __name__ == "__main__":
    unittest.main()
