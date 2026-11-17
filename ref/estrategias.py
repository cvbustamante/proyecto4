"""Familias de estrategias candidatas, todas con aritmetica entera.

Cada fabrica devuelve un agente: funcion p -> byte de decision.
La regla de ordenes es comun (ver Ordenes): objetivo largo -> comprar 63 mientras
alcance para al menos QMIN acciones; objetivo plano -> vender 63 siempre (gratis
si no hay acciones).
"""
from maestra import CAJA0, COMISION

COMPRA = 0x40 | 63
VENTA = 0x80 | 63
NADA = 0x00


class Ordenes:
    """Copia propia de caja y acciones, para no mandar compras residuales."""

    def __init__(self, qmin=8):
        self.caja = CAJA0
        self.acc = 0
        self.ult = NADA
        self.qmin = qmin

    def aplicar(self, p):
        # la decision anterior se ejecuto al precio que acaba de llegar
        d = self.ult
        q = d & 63
        if d >> 6 == 1:
            lim = (self.caja - COMISION) // p if self.caja >= COMISION else 0
            q = min(q, lim)
            if q > 0:
                self.caja -= q * p + COMISION
                self.acc += q
        elif d >> 6 == 2:
            q = min(q, self.acc)
            if q > 0:
                self.caja += q * p - COMISION
                self.acc -= q

    def decidir(self, largo, p):
        if largo:
            d = COMPRA if self.caja - COMISION >= self.qmin * p else NADA
        else:
            d = VENTA if self.acc > 0 else NADA
        self.ult = d
        return d


def ema_cruce(f, s, h, F=8, qmin=8, warm=0):
    """Largo si EMA_f - EMA_s > h (en unidades de precio * 2^F), plano si < -h."""
    st = {"init": False, "a": 0, "b": 0, "largo": False, "n": 0}
    o = Ordenes(qmin)

    def ag(p):
        o.aplicar(p)
        P = p << F
        if not st["init"]:
            st["a"] = st["b"] = P
            st["init"] = True
        st["a"] += (P - st["a"]) >> f
        st["b"] += (P - st["b"]) >> s
        st["n"] += 1
        diff = st["a"] - st["b"]
        if diff > h:
            st["largo"] = True
        elif diff < -h:
            st["largo"] = False
        if st["n"] <= warm:
            return o.decidir(False, p)
        return o.decidir(st["largo"], p)
    return ag


def precio_vs_ema(s, h, F=8, qmin=8):
    """Largo si p > EMA_s + h, plano si p < EMA_s - h."""
    return ema_cruce(0, s, h, F, qmin)


def pendiente_ema(s, L, h, F=8, qmin=8):
    """Momentum suavizado: EMA_s hoy vs EMA_s hace L ticks (buffer circular)."""
    st = {"init": False, "b": 0, "buf": [], "largo": False}
    o = Ordenes(qmin)

    def ag(p):
        o.aplicar(p)
        P = p << F
        if not st["init"]:
            st["b"] = P
            st["buf"] = [P] * L
            st["i"] = 0
            st["init"] = True
        st["b"] += (P - st["b"]) >> s
        old = st["buf"][st["i"]]
        st["buf"][st["i"]] = st["b"]
        st["i"] = (st["i"] + 1) % L
        d = st["b"] - old
        if d > h:
            st["largo"] = True
        elif d < -h:
            st["largo"] = False
        return o.decidir(st["largo"], p)
    return ag


def macd(f, s, g, h, F=8, qmin=8):
    """MACD = EMA_f - EMA_s, senal = EMA_g(MACD). Largo si MACD > senal + h."""
    st = {"init": False}
    o = Ordenes(qmin)

    def ag(p):
        o.aplicar(p)
        P = p << F
        if not st["init"]:
            st.update(a=P, b=P, m=0, largo=False, init=True)
        st["a"] += (P - st["a"]) >> f
        st["b"] += (P - st["b"]) >> s
        m = st["a"] - st["b"]
        st["m"] += (m - st["m"]) >> g
        d = m - st["m"]
        if d > h:
            st["largo"] = True
        elif d < -h:
            st["largo"] = False
        return o.decidir(st["largo"], p)
    return ag


def ruptura(L, F=8, qmin=8):
    """Canal tipo Donchian con maximo/minimo que decaen: largo al romper el maximo,
    plano al romper el minimo. El decaimiento es 1/2^L del ancho del canal por tick."""
    st = {"init": False}
    o = Ordenes(qmin)

    def ag(p):
        o.aplicar(p)
        P = p << F
        if not st["init"]:
            st.update(hi=P, lo=P, largo=False, init=True)
        ancho = st["hi"] - st["lo"]
        st["hi"] -= ancho >> L
        st["lo"] += ancho >> L
        if P > st["hi"]:
            st["hi"] = P
            st["largo"] = True
        if P < st["lo"]:
            st["lo"] = P
            st["largo"] = False
        return o.decidir(st["largo"], p)
    return ag


def siempre(largo, qmin=8):
    o = Ordenes(qmin)

    def ag(p):
        o.aplicar(p)
        return o.decidir(largo, p)
    return ag


def ema_cruce_rel(f, s, m, F=8, qmin=8, warm=0):
    """Como ema_cruce pero con histeresis relativa al precio:
    largo si (EMA_f - EMA_s) * 2^m > EMA_s, plano si < -EMA_s.
    O sea el umbral es 2^-m del precio (m=5 -> 3.1%)."""
    st = {"init": False, "largo": False, "n": 0}
    o = Ordenes(qmin)

    def ag(p):
        o.aplicar(p)
        P = p << F
        if not st["init"]:
            st.update(a=P, b=P, init=True)
        st["a"] += (P - st["a"]) >> f
        st["b"] += (P - st["b"]) >> s
        st["n"] += 1
        d = (st["a"] - st["b"]) << m
        if d > st["b"]:
            st["largo"] = True
        elif d < -st["b"]:
            st["largo"] = False
        if st["n"] <= warm:
            return o.decidir(False, p)
        return o.decidir(st["largo"], p)
    return ag


def tendencia(f, s, m_in, m_out, ini_largo, F=8, qmin=8):
    """Familia final: cruce de EMAs con histeresis relativa y asimetrica.
    d = EMA_f - EMA_s.  Entra (largo) si d*2^m_in > EMA_s, sale si d*2^m_out < -EMA_s.
    ini_largo: parte comprado (como comprar y mantener) hasta que aparezca una bajada."""
    st = {"init": False}
    o = Ordenes(qmin)

    def ag(p):
        o.aplicar(p)
        P = p << F
        if not st["init"]:
            st.update(a=P, b=P, largo=ini_largo, init=True)
        st["a"] += (P - st["a"]) >> f
        st["b"] += (P - st["b"]) >> s
        d = st["a"] - st["b"]
        if (d << m_in) > st["b"]:
            st["largo"] = True
        elif (d << m_out) < -st["b"]:
            st["largo"] = False
        return o.decidir(st["largo"], p)
    return ag
