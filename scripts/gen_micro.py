#!/usr/bin/env python3
"""Genera sw/micro.s: micro-benchmarks del costo en ciclos de cada tipo de instruccion.

Cada prueba: lw del contador de ciclos, 16 copias de la instruccion, lw del contador,
y guarda la diferencia en res[i]. La prueba 0 no tiene nada en medio (overhead de medir).
tb/tb_micro.sv corre el programa y calcula (dif - overhead) / 16.

python3 scripts/gen_micro.py
"""
import os

N = 16
# nombre, instruccion (se repite N veces), preparacion (antes de medir)
PRUEBAS = [
    ("vacio", None, []),
    ("add", "add x5, x6, x7", []),
    ("addi", "addi x5, x6, 1", []),
    ("lui", "lui x5, 0x12345", []),
    ("lw RAM", "lw x5, dato(x0)", []),
    ("lh RAM", "lh x5, dato+2(x0)", []),
    ("lw MMIO", "lw x5, 8(x3)", []),
    ("sw RAM", "sw x6, dato(x0)", []),
    ("sb RAM", "sb x6, dato+1(x0)", []),
    ("beq no tomado", "beq x6, x7, fin", ["li x6, 1", "li x7, 2"]),
    ("beq tomado", "@TOMADO", []),
    ("jal", "@JAL", []),
    ("jalr", "@JALR", []),
    ("srai (variante shift)", "srai x5, x6, 4", []),
    ("ema4 (variante ema)", "ema4 x5, x5, x6", []),
]


def bloque(i, nombre, ins, prep):
    out = [f"# prueba {i}: {nombre}"]
    out += [f"    {p}" for p in prep]
    out.append("    lw   x1, 12(x3)")
    if ins == "@TOMADO":
        for j in range(N):
            out.append(f"    beq  x0, x0, t{i}_{j}")
            out.append(f"t{i}_{j}:")
    elif ins == "@JAL":
        for j in range(N):
            out.append(f"    jal  x0, t{i}_{j}")
            out.append(f"t{i}_{j}:")
    elif ins == "@JALR":
        # jalr a la instruccion siguiente: x8 apunta a ella (el la no se mide)
        out.pop()  # la medicion va despues de preparar la direccion
        out.append("    la   x8, j%d_0" % i)
        out.append("    lw   x1, 12(x3)")
        for j in range(N):
            out.append(f"    jalr x0, 0(x8)")
            out.append(f"j{i}_{j}:")
            out.append(f"    addi x8, x8, 8")
        out.append(f"# (cada jalr va con un addi de 2 ciclos, se resta en el tb)")
    elif ins:
        out += [f"    {ins}"] * N
    out.append("    lw   x2, 12(x3)")
    out.append("    sub  x2, x2, x1")
    out.append(f"    sw   x2, res+{4 * i}(x0)")
    return out


def main():
    lines = [
        "# micro.s: generado por scripts/gen_micro.py, no editar a mano.",
        "# Mide los ciclos de cada tipo de instruccion con el contador de ciclos (0x8000000C).",
        "    li   x3, 0x80000000",
        "    li   x6, 3",
        "    li   x7, 5",
    ]
    for i, (n, ins, prep) in enumerate(PRUEBAS):
        lines += bloque(i, n, ins, prep)
    lines += ["    li   x1, 1", "    sw   x1, listo(x0)", "fin:", "    j    fin", "    .align 2",
              "listo: .word 0", "dato:  .word 0x12345678", f"res:   .space {4 * len(PRUEBAS)}"]
    path = os.path.join(os.path.dirname(__file__), "..", "sw", "micro.s")
    open(path, "w", newline="\n").write("\n".join(lines) + "\n")
    with open(os.path.join(os.path.dirname(__file__), "..", "build", "micro_nombres.txt"), "w", newline="\n") as f:
        for n, _, _ in PRUEBAS:
            f.write(n + "\n")
    print("escribi sw/micro.s con", len(PRUEBAS), "pruebas")


if __name__ == "__main__":
    main()
