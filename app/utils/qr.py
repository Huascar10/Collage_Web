"""Generador QR ISO/IEC 18004 puro en Python (sin dependencias externas) con salida SVG.

Soporta modo Byte (UTF-8), versiones 1 a 10 y nivel de corrección de errores M (15%),
suficiente para cualquier URL del álbum o de un recuerdo individual (hasta 213 bytes).
"""
from __future__ import annotations

from html import escape

# Parámetros oficiales ISO/IEC 18004 para Nivel M (versiones 1..10):
# (total_codewords, ec_per_block, group1_blocks, group1_data, group2_blocks, group2_data, align_coords)
_VERSION_TABLE: dict[int, tuple[int, int, int, int, int, int, list[int]]] = {
    1: (26, 10, 1, 16, 0, 0, []),
    2: (44, 16, 1, 28, 0, 0, [6, 18]),
    3: (70, 26, 1, 44, 0, 0, [6, 22]),
    4: (100, 18, 2, 32, 0, 0, [6, 26]),
    5: (134, 24, 2, 43, 0, 0, [6, 30]),
    6: (172, 16, 4, 27, 0, 0, [6, 34]),
    7: (196, 18, 4, 31, 0, 0, [6, 22, 38]),
    8: (242, 22, 2, 38, 2, 39, [6, 24, 42]),
    9: (292, 22, 3, 36, 2, 37, [6, 26, 46]),
    10: (346, 26, 4, 43, 1, 44, [6, 28, 50]),
}

# Tablas GF(256) con polinomio primitivo 0x11D
_GF_EXP = [0] * 512
_GF_LOG = [0] * 256
_x = 1
for _i in range(255):
    _GF_EXP[_i] = _x
    _GF_LOG[_x] = _i
    _x <<= 1
    if _x & 0x100:
        _x ^= 0x11D
for _i in range(255, 512):
    _GF_EXP[_i] = _GF_EXP[_i - 255]


def _gf_mul(a: int, b: int) -> int:
    if a == 0 or b == 0:
        return 0
    return _GF_EXP[_GF_LOG[a] + _GF_LOG[b]]


def _rs_generator_poly(degree: int) -> list[int]:
    poly = [1]
    for i in range(degree):
        factor = [1, _GF_EXP[i]]
        result = [0] * (len(poly) + 1)
        for j, a in enumerate(poly):
            for k, b in enumerate(factor):
                result[j + k] ^= _gf_mul(a, b)
        poly = result
    return poly


def _rs_remainder(data: list[int], ec_count: int) -> list[int]:
    gen = _rs_generator_poly(ec_count)
    reg = [0] * ec_count
    for byte in data:
        factor = byte ^ reg[0]
        reg = reg[1:] + [0]
        if factor != 0:
            for i in range(ec_count):
                reg[i] ^= _gf_mul(gen[i + 1], factor)
    return reg


def _choose_version(payload_len: int) -> int:
    for version, params in _VERSION_TABLE.items():
        _, _, g1b, g1d, g2b, g2d, _ = params
        total_data_bytes = g1b * g1d + g2b * g2d
        count_bits = 8 if version <= 9 else 16
        capacity_bits = total_data_bytes * 8 - 4 - count_bits
        if payload_len * 8 <= capacity_bits:
            return version
    raise ValueError("El texto es demasiado largo para generar el código QR (máximo 213 bytes).")


def _encode_data_codewords(payload: bytes, version: int) -> list[int]:
    _, ec_per_block, g1b, g1d, g2b, g2d, _ = _VERSION_TABLE[version]
    total_data_bytes = g1b * g1d + g2b * g2d
    count_bits = 8 if version <= 9 else 16

    bits: list[int] = []

    def append_bits(val: int, length: int) -> None:
        for shift in range(length - 1, -1, -1):
            bits.append((val >> shift) & 1)

    # Modo Byte (0100) + longitud + bytes UTF-8
    append_bits(0b0100, 4)
    append_bits(len(payload), count_bits)
    for b in payload:
        append_bits(b, 8)

    # Terminador (hasta 4 ceros) y relleno a múltiplo de 8
    max_bits = total_data_bytes * 8
    append_bits(0, min(4, max_bits - len(bits)))
    while len(bits) % 8 != 0:
        bits.append(0)

    data_bytes = [
        int("".join(str(bit) for bit in bits[i : i + 8]), 2)
        for i in range(0, len(bits), 8)
    ]

    pad_cycle = (0xEC, 0x11)
    idx = 0
    while len(data_bytes) < total_data_bytes:
        data_bytes.append(pad_cycle[idx % 2])
        idx += 1

    # Dividir en bloques y calcular Reed-Solomon
    data_blocks: list[list[int]] = []
    ec_blocks: list[list[int]] = []
    offset = 0
    for _ in range(g1b):
        blk = data_bytes[offset : offset + g1d]
        offset += g1d
        data_blocks.append(blk)
        ec_blocks.append(_rs_remainder(blk, ec_per_block))
    for _ in range(g2b):
        blk = data_bytes[offset : offset + g2d]
        offset += g2d
        data_blocks.append(blk)
        ec_blocks.append(_rs_remainder(blk, ec_per_block))

    # Entrelazado de bloques de datos y EC
    interleaved: list[int] = []
    max_data_len = max(len(b) for b in data_blocks)
    for i in range(max_data_len):
        for blk in data_blocks:
            if i < len(blk):
                interleaved.append(blk[i])
    for i in range(ec_per_block):
        for blk in ec_blocks:
            interleaved.append(blk[i])

    return interleaved


def _format_bits(mask: int) -> int:
    # Nivel M = 0b00; datos de 5 bits = (ec_bits << 3) | mask
    data = (0b00 << 3) | mask
    rem = data << 10
    for shift in range(4, -1, -1):
        if rem & (1 << (shift + 10)):
            rem ^= 0x537 << shift
    return ((data << 10) | rem) ^ 0x5412


def _version_bits(version: int) -> int:
    rem = version << 12
    for shift in range(5, -1, -1):
        if rem & (1 << (shift + 12)):
            rem ^= 0x1F25 << shift
    return (version << 12) | rem


def _build_base_matrix(version: int) -> tuple[list[list[bool]], list[list[bool]]]:
    size = 17 + 4 * version
    modules = [[False] * size for _ in range(size)]
    is_func = [[False] * size for _ in range(size)]

    def set_func(r: int, c: int, val: bool) -> None:
        modules[r][c] = val
        is_func[r][c] = True

    def place_finder(top: int, left: int) -> None:
        for dr in range(-1, 8):
            for dc in range(-1, 8):
                r, c = top + dr, left + dc
                if 0 <= r < size and 0 <= c < size:
                    in_outer = 0 <= dr <= 6 and 0 <= dc <= 6
                    on_border = dr in (0, 6) or dc in (0, 6)
                    in_center = 2 <= dr <= 4 and 2 <= dc <= 4
                    set_func(r, c, in_outer and (on_border or in_center))

    place_finder(0, 0)
    place_finder(0, size - 7)
    place_finder(size - 7, 0)

    # Patrones de temporización
    for i in range(8, size - 8):
        set_func(6, i, i % 2 == 0)
        set_func(i, 6, i % 2 == 0)

    # Patrones de alineamiento
    align = _VERSION_TABLE[version][6]
    for r_center in align:
        for c_center in align:
            if (r_center == 6 and c_center == 6) or (
                r_center == 6 and c_center == align[-1]
            ) or (r_center == align[-1] and c_center == 6):
                continue
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    val = max(abs(dr), abs(dc)) != 1
                    set_func(r_center + dr, c_center + dc, val)

    # Reservar zonas de información de formato y módulo oscuro fijo
    for i in range(9):
        if i != 6:
            set_func(8, i, False)
            set_func(i, 8, False)
    for i in range(8):
        set_func(8, size - 1 - i, False)
        set_func(size - 1 - i, 8, False)
    set_func(size - 8, 8, True)  # Dark module

    # Información de versión (>= 7)
    if version >= 7:
        vbits = _version_bits(version)
        for i in range(18):
            bit = bool((vbits >> i) & 1)
            r = i // 3
            c = size - 11 + (i % 3)
            set_func(r, c, bit)
            set_func(c, r, bit)

    return modules, is_func


def _apply_format(modules: list[list[bool]], mask: int) -> None:
    size = len(modules)
    fbits = _format_bits(mask)

    # Copia 1 alrededor de esquina superior izquierda
    coords1_r = [0, 1, 2, 3, 4, 5, 7, 8, 8, 8, 8, 8, 8, 8, 8]
    coords1_c = [8, 8, 8, 8, 8, 8, 8, 8, 7, 5, 4, 3, 2, 1, 0]
    for i in range(15):
        bit = bool((fbits >> i) & 1)
        modules[coords1_r[i]][coords1_c[i]] = bit

    # Copia 2 (derecha arriba e izquierda abajo)
    for i in range(8):
        bit = bool((fbits >> i) & 1)
        modules[8][size - 1 - i] = bit
    for i in range(8, 15):
        bit = bool((fbits >> i) & 1)
        modules[size - 15 + i][8] = bit


def _mask_condition(mask: int, r: int, c: int) -> bool:
    if mask == 0:
        return (r + c) % 2 == 0
    if mask == 1:
        return r % 2 == 0
    if mask == 2:
        return c % 3 == 0
    if mask == 3:
        return (r + c) % 3 == 0
    if mask == 4:
        return (r // 2 + c // 3) % 2 == 0
    if mask == 5:
        return ((r * c) % 2) + ((r * c) % 3) == 0
    if mask == 6:
        return (((r * c) % 2) + ((r * c) % 3)) % 2 == 0
    return (((r + c) % 2) + ((r * c) % 3)) % 2 == 0


def _penalty_score(modules: list[list[bool]]) -> int:
    size = len(modules)
    score = 0

    # Regla 1: 5+ módulos iguales seguidos por fila/columna
    for r in range(size):
        run_color = modules[r][0]
        run_len = 1
        for c in range(1, size):
            if modules[r][c] == run_color:
                run_len += 1
            else:
                if run_len >= 5:
                    score += 3 + (run_len - 5)
                run_color = modules[r][c]
                run_len = 1
        if run_len >= 5:
            score += 3 + (run_len - 5)

    for c in range(size):
        run_color = modules[0][c]
        run_len = 1
        for r in range(1, size):
            if modules[r][c] == run_color:
                run_len += 1
            else:
                if run_len >= 5:
                    score += 3 + (run_len - 5)
                run_color = modules[r][c]
                run_len = 1
        if run_len >= 5:
            score += 3 + (run_len - 5)

    # Regla 2: bloques 2x2
    for r in range(size - 1):
        for c in range(size - 1):
            v = modules[r][c]
            if v == modules[r][c + 1] == modules[r + 1][c] == modules[r + 1][c + 1]:
                score += 3

    # Regla 3: patrón tipo finder
    pat1 = [True, False, True, True, True, False, True, False, False, False, False]
    pat2 = [False, False, False, False, True, False, True, True, True, False, True]
    for r in range(size):
        row = modules[r]
        for c in range(size - 10):
            seg = row[c : c + 11]
            if seg == pat1 or seg == pat2:
                score += 40
    for c in range(size):
        col = [modules[r][c] for r in range(size)]
        for r in range(size - 10):
            seg = col[r : r + 11]
            if seg == pat1 or seg == pat2:
                score += 40

    # Regla 4: proporción de módulos oscuros
    dark = sum(1 for row in modules for cell in row if cell)
    total = size * size
    k = abs((dark * 100 // total) - 50) // 5
    score += k * 10
    return score


def generate_qr_matrix(text: str) -> list[list[bool]]:
    """Genera la matriz booleana oficial ISO/IEC 18004 (True = oscuro) para `text`."""
    payload = text.encode("utf-8")
    version = _choose_version(len(payload))
    codewords = _encode_data_codewords(payload, version)
    base_modules, is_func = _build_base_matrix(version)
    size = len(base_modules)

    # Flujo zigzag de bits de datos
    bit_stream: list[bool] = []
    for cw in codewords:
        for shift in range(7, -1, -1):
            bit_stream.append(bool((cw >> shift) & 1))

    bit_idx = 0
    upward = True
    col = size - 1
    while col > 0:
        if col == 6:
            col -= 1
        rows = range(size - 1, -1, -1) if upward else range(size)
        for r in rows:
            for dc in (0, -1):
                c = col + dc
                if not is_func[r][c]:
                    base_modules[r][c] = bit_stream[bit_idx] if bit_idx < len(bit_stream) else False
                    bit_idx += 1
        col -= 2
        upward = not upward

    # Evaluar las 8 máscaras y escoger la de menor penalización
    best_matrix = None
    best_score = 10**9
    for mask in range(8):
        cand = [row[:] for row in base_modules]
        for r in range(size):
            for c in range(size):
                if not is_func[r][c] and _mask_condition(mask, r, c):
                    cand[r][c] = not cand[r][c]
        _apply_format(cand, mask)
        score = _penalty_score(cand)
        if score < best_score:
            best_score = score
            best_matrix = cand

    assert best_matrix is not None
    return best_matrix


def generate_qr_svg(
    text: str,
    fg_color: str = "#795638",
    bg_color: str = "#FFFCEF",
    quiet_zone: int = 4,
) -> str:
    """Devuelve un SVG limpio y escaneable en la paleta oficial de Nuestra Historia."""
    matrix = generate_qr_matrix(text)
    size = len(matrix)
    total = size + quiet_zone * 2
    rects: list[str] = []
    for r, row in enumerate(matrix):
        for c, dark in enumerate(row):
            if dark:
                x = c + quiet_zone
                y = r + quiet_zone
                rects.append(f'<rect x="{x}" y="{y}" width="1" height="1" rx="0.12"/>')
    safe_title = escape(f"Código QR para {text}")
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {total} {total}" '
        f'role="img" aria-label="{safe_title}" shape-rendering="geometricPrecision">'
        f"<title>{safe_title}</title>"
        f'<rect width="{total}" height="{total}" fill="{bg_color}" rx="1.5"/>'
        f'<g fill="{fg_color}">{"".join(rects)}</g>'
        "</svg>"
    )
