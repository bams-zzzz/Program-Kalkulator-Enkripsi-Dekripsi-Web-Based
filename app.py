from flask import Flask, render_template, request, jsonify
import math, string

app = Flask(__name__)

# ─────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────
def gcd(a, b):
    while b: a, b = b, a % b
    return a

def mod_inverse(a, m):
    for x in range(1, m):
        if (a * x) % m == 1:
            return x
    return None

# ─────────────────────────────────────────────
# VIGENERE – step by step
# ─────────────────────────────────────────────
def vigenere_steps(plaintext, key, mode='encrypt'):
    key = key.upper()
    text = plaintext.upper()
    steps = []
    result_chars = []
    key_index = 0

    # Build tableau header (just A-Z label)
    for char in text:
        if char.isalpha():
            p = ord(char) - ord('A')
            k_char = key[key_index % len(key)]
            k = ord(k_char) - ord('A')

            if mode == 'encrypt':
                c = (p + k) % 26
                formula = f"({char}={p} + {k_char}={k}) mod 26 = {c}"
                out_char = chr(c + ord('A'))
            else:
                c = (p - k + 26) % 26
                formula = f"({char}={p} − {k_char}={k} + 26) mod 26 = {c}"
                out_char = chr(c + ord('A'))

            steps.append({
                'plain': char,
                'key_char': k_char,
                'plain_num': p,
                'key_num': k,
                'result_num': c,
                'result_char': out_char,
                'formula': formula
            })
            result_chars.append(out_char)
            key_index += 1
        else:
            steps.append({'plain': char, 'key_char': '-', 'plain_num': '-',
                          'key_num': '-', 'result_num': '-', 'result_char': char,
                          'formula': 'Karakter bukan huruf, tidak diubah'})
            result_chars.append(char)

    # Extended key display
    ext_key = []
    ki = 0
    for ch in text:
        if ch.isalpha():
            ext_key.append(key[ki % len(key)])
            ki += 1
        else:
            ext_key.append('-')

    return {
        'result': ''.join(result_chars),
        'steps': steps,
        'extended_key': ext_key,
        'formula_general': 'C = (P + K) mod 26' if mode == 'encrypt' else 'P = (C − K + 26) mod 26',
        'key': key
    }

# ─────────────────────────────────────────────
# AFFINE – step by step
# ─────────────────────────────────────────────
def affine_steps(plaintext, a, b, mode='encrypt'):
    if gcd(a, 26) != 1:
        raise ValueError(f"Nilai a={a} tidak valid. a harus relatif prima dengan 26. Nilai valid: 1,3,5,7,9,11,15,17,19,21,23,25")
    a_inv = mod_inverse(a, 26)
    text = plaintext.upper()
    steps = []
    result_chars = []

    for char in text:
        if char.isalpha():
            x = ord(char) - ord('A')
            if mode == 'encrypt':
                c = (a * x + b) % 26
                formula = f"({a}×{x} + {b}) mod 26 = ({a*x + b}) mod 26 = {c}"
                out_char = chr(c + ord('A'))
            else:
                c = (a_inv * (x - b) % 26) % 26
                formula = f"{a_inv}×({x}−{b}) mod 26 = {a_inv}×{(x-b)%26} mod 26 = {c}"
                out_char = chr(c + ord('A'))
            steps.append({'char': char, 'x': x, 'result_num': c,
                          'result_char': out_char, 'formula': formula})
            result_chars.append(out_char)
        else:
            steps.append({'char': char, 'x': '-', 'result_num': '-',
                          'result_char': char, 'formula': 'Bukan huruf, tidak diubah'})
            result_chars.append(char)

    return {
        'result': ''.join(result_chars),
        'steps': steps,
        'a': a, 'b': b, 'a_inv': a_inv,
        'formula_general': f'E(x) = ({a}x + {b}) mod 26' if mode == 'encrypt' else f'D(x) = {a_inv}(x − {b}) mod 26'
    }

# ─────────────────────────────────────────────
# PLAYFAIR – step by step
# ─────────────────────────────────────────────
def create_playfair_matrix(key):
    key = key.upper().replace('J', 'I')
    seen = []
    for ch in key:
        if ch.isalpha() and ch not in seen:
            seen.append(ch)
    for ch in string.ascii_uppercase:
        if ch != 'J' and ch not in seen:
            seen.append(ch)
    return [seen[i*5:(i+1)*5] for i in range(5)]

def find_pos(matrix, char):
    for r, row in enumerate(matrix):
        if char in row:
            return r, row.index(char)

def playfair_prepare(text):
    """
    Kembalikan dua list:
    - processed : huruf-huruf setelah J→I, padding X, siap dienkripsi
    - display   : sama dengan processed tapi huruf yang asalnya J ditampilkan 'I/J'
    """
    text = text.upper()
    original = list(text)  # simpan asli sebelum replace
    text = text.replace('J', 'I')
    text = ''.join(c for c in text if c.isalpha())
    orig_clean = ''.join(c for c in ''.join(original) if c.isalpha())

    result = []
    orig_result = []
    i = 0
    while i < len(text):
        result.append(text[i])
        orig_result.append(orig_clean[i] if i < len(orig_clean) else text[i])
        if i + 1 < len(text):
            if text[i] == text[i+1]:
                result.append('Q')
                orig_result.append('Q')
            else:
                result.append(text[i+1])
                orig_result.append(orig_clean[i+1] if i+1 < len(orig_clean) else text[i+1])
                i += 1
        else:
            result.append('Q')
            orig_result.append('Q')
        i += 1

    # display: kalau huruf asli J tapi di result jadi I → tampilkan I/J
    display = []
    for r, o in zip(result, orig_result):
        if r == 'I' and o == 'J':
            display.append('I/J')
        else:
            display.append(r)

    return result, display

def playfair_steps(plaintext, key, mode='encrypt'):
    matrix = create_playfair_matrix(key)
    pairs_list, display_list = playfair_prepare(plaintext)
    steps = []
    result_chars = []
    d = 1 if mode == 'encrypt' else -1

    for i in range(0, len(pairs_list), 2):
        a, b = pairs_list[i], pairs_list[i+1]
        da, db = display_list[i], display_list[i+1]  # label untuk tampilan
        ra, ca = find_pos(matrix, a)
        rb, cb = find_pos(matrix, b)

        if ra == rb:
            rule = 'Baris sama → geser kolom kanan' if mode == 'encrypt' else 'Baris sama → geser kolom kiri'
            oc1 = matrix[ra][(ca + d) % 5]
            oc2 = matrix[rb][(cb + d) % 5]
        elif ca == cb:
            rule = 'Kolom sama → geser baris bawah' if mode == 'encrypt' else 'Kolom sama → geser baris atas'
            oc1 = matrix[(ra + d) % 5][ca]
            oc2 = matrix[(rb + d) % 5][cb]
        else:
            rule = 'Persegi → tukar kolom'
            oc1 = matrix[ra][cb]
            oc2 = matrix[rb][ca]

        steps.append({
            'pair': f'{da}–{db}',       # label display (I/J jika perlu), pisah dengan dash
            'pair_raw': f'{a}{b}',     # nilai aktual untuk proses
            'a': da, 'b': db,
            'pos_a': f'({ra},{ca})', 'pos_b': f'({rb},{cb})',
            'rule': rule,
            'out': f'{oc1}{oc2}',
            'oc1': oc1, 'oc2': oc2
        })
        result_chars.extend([oc1, oc2])

    return {
        'result': ''.join(result_chars),
        'matrix': matrix,
        'prepared_text': ' '.join(display_list),   # spasi antar huruf agar I/J jelas
        'pairs': [f"{display_list[i]}–{display_list[i+1]}" for i in range(0, len(display_list), 2)],
        'steps': steps
    }

# ─────────────────────────────────────────────
# HILL – step by step
# ─────────────────────────────────────────────
def mat_mul(A, B, mod=26):
    n, m, k = len(A), len(B[0]), len(B)
    R = [[0]*m for _ in range(n)]
    for i in range(n):
        for j in range(m):
            for l in range(k):
                R[i][j] += A[i][l] * B[l][j]
            R[i][j] %= mod
    return R

def mat_det(M):
    n = len(M)
    if n == 1: return M[0][0]
    if n == 2: return M[0][0]*M[1][1] - M[0][1]*M[1][0]
    d = 0
    for c in range(n):
        sub = [[M[r][cc] for cc in range(n) if cc != c] for r in range(1, n)]
        d += ((-1)**c) * M[0][c] * mat_det(sub)
    return d

def mat_adj(M):
    n = len(M)
    cofs = []
    for r in range(n):
        row = []
        for c in range(n):
            minor = [[M[i][j] for j in range(n) if j != c] for i in range(n) if i != r]
            if len(minor) == 1 and len(minor[0]) == 1:
                dm = minor[0][0]
            else:
                dm = mat_det(minor)
            row.append(((-1)**(r+c)) * dm)
        cofs.append(row)
    return [[cofs[j][i] for j in range(n)] for i in range(n)]

def mat_inv_mod(M, mod=26):
    det = mat_det(M) % mod
    det_inv = mod_inverse(det % mod, mod)
    if det_inv is None:
        raise ValueError(f"Matriks tidak dapat diinversikan. det={det}, tidak coprime dengan 26.")
    adj = mat_adj(M)
    n = len(M)
    return [[(det_inv * adj[i][j]) % mod for j in range(n)] for i in range(n)]

def parse_matrix(s):
    rows = s.strip().split(';')
    M = [[int(x.strip()) for x in r.split(',')] for r in rows]
    n = len(M)
    for row in M:
        if len(row) != n:
            raise ValueError("Matriks harus n×n.")
    return M

def hill_steps(plaintext, key_matrix, mode='encrypt'):
    n = len(key_matrix)
    text = ''.join(c for c in plaintext.upper() if c.isalpha())
    while len(text) % n != 0:
        text += 'X'

    if mode == 'decrypt':
        use_matrix = mat_inv_mod(key_matrix)
        matrix_label = 'Matriks Kunci Invers (K⁻¹)'
    else:
        use_matrix = key_matrix
        matrix_label = 'Matriks Kunci (K)'

    steps = []
    result_chars = []

    for i in range(0, len(text), n):
        block_chars = list(text[i:i+n])
        block_nums = [ord(c) - ord('A') for c in block_chars]
        vec = [[x] for x in block_nums]
        out_vec = mat_mul(use_matrix, vec)
        out_nums = [row[0] for row in out_vec]
        out_chars = [chr(x + ord('A')) for x in out_nums]

        # Build formula string
        formula_rows = []
        for r in range(n):
            terms = ' + '.join([f"{use_matrix[r][c]}×{block_nums[c]}" for c in range(n)])
            raw = sum(use_matrix[r][c] * block_nums[c] for c in range(n))
            formula_rows.append(f"{terms} = {raw} mod 26 = {out_nums[r]} ({out_chars[r]})")

        steps.append({
            'block': ''.join(block_chars),
            'block_nums': block_nums,
            'out_nums': out_nums,
            'out_chars': out_chars,
            'formula_rows': formula_rows
        })
        result_chars.extend(out_chars)

    det = mat_det(key_matrix) % 26
    return {
        'result': ''.join(result_chars),
        'key_matrix': key_matrix,
        'use_matrix': use_matrix,
        'matrix_label': matrix_label,
        'det': mat_det(key_matrix),
        'det_mod26': det,
        'n': n,
        'padded_text': text,
        'steps': steps
    }

# ─────────────────────────────────────────────
# ENIGMA / ROTOR CIPHER – sesuai materi kuliah
# Referensi: slide Kriptografi Klasik (Bellia Dwi Cahya Putri)
#
# Konsep:
#   - Ada N buah kunci substitusi (K0, K1, ..., KN-1)
#   - Rotor berputar siklik: 0,1,2,...,N-1,0,1,2,...
#   - Setiap huruf ke-i dienkripsi pakai K[posisi_rotor % N]
#   - Kunci substitusi: string 26 huruf, huruf ke-x pada alfabet
#     digantikan oleh huruf ke-x pada string kunci tersebut
# ─────────────────────────────────────────────

def parse_rotor_keys(keys_str):
    """
    Format: satu kunci per baris.
    - Setiap kunci boleh berbeda panjang (bebas, 1–26 huruf)
    - Semua huruf dalam satu kunci harus unik (tidak duplikat)
    - Semua huruf harus berasal dari A-Z
    - Alfabet untuk kunci Ki = huruf-huruf yang ada di Ki itu sendiri,
      diurutkan A-Z
    """
    FULL = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
    keys = []
    alphabets = []  # alfabet spesifik tiap kunci

    for line in keys_str.strip().split('\n'):
        line = line.strip().upper()
        if not line:
            continue
        key = ''.join(c for c in line if c.isalpha())
        if not key:
            continue

        # Validasi: semua huruf harus A-Z
        for ch in key:
            if ch not in FULL:
                raise ValueError(f"Huruf '{ch}' bukan huruf alfabet A-Z.")

        # Validasi: tidak boleh ada duplikat dalam satu kunci
        if len(set(key)) != len(key):
            seen = []
            for ch in key:
                if ch in seen:
                    raise ValueError(
                        f"K{len(keys)} = '{key}' mengandung huruf duplikat: '{ch}'."
                    )
                seen.append(ch)

        # Validasi panjang 1–26
        if len(key) > 26:
            raise ValueError(
                f"K{len(keys)} terlalu panjang ({len(key)} huruf). Maksimal 26 huruf."
            )

        # Alfabet untuk kunci ini = huruf-huruf di kunci, diurutkan A-Z
        alphabet_i = ''.join(sorted(set(key)))
        keys.append(key)
        alphabets.append(alphabet_i)

    if not keys:
        raise ValueError("Minimal harus ada 1 kunci rotor.")

    return keys, alphabets


def enigma_rotor_steps(plaintext, keys_str, start_pos, mode='encrypt'):
    """
    Rotor Cipher sesuai materi kuliah.
    Setiap kunci Ki punya alfabet sendiri = huruf-huruf di Ki diurutkan A-Z.
    Huruf input yang tidak ada di alfabet kunci aktif → dilewati.

    Enkripsi: cari posisi huruf di alfabet Ki → ambil huruf Ki[posisi]
    Dekripsi: cari posisi huruf di Ki       → ambil alfabet Ki[posisi]
    Rotor berputar ke kunci berikutnya setiap 1 huruf yang berhasil diproses.
    """
    keys, alphabets = parse_rotor_keys(keys_str)
    n_keys = len(keys)
    text = plaintext.upper()

    steps = []
    result_chars = []
    rotor_pos = start_pos % n_keys
    char_index = 0

    for char in text:
        ki = rotor_pos % n_keys
        active_key = keys[ki]
        alphabet_i = alphabets[ki]

        # Huruf tidak ada di alfabet kunci aktif → lewati, rotor tidak berputar
        if char not in alphabet_i:
            steps.append({
                'i': '-',
                'char': char,
                'rotor_pos': ki,
                'active_key': f'K{ki}',
                'active_key_str': active_key,
                'alphabet_i': alphabet_i,
                'pos_in': '-',
                'output': char,
                'formula': f"'{char}' tidak ada di alfabet K{ki} = {{{alphabet_i}}}, dilewati"
            })
            result_chars.append(char)
            continue

        if mode == 'encrypt':
            pos = alphabet_i.index(char)
            out_char = active_key[pos]
            formula = (
                f"'{char}' = posisi {pos} di alfabet K{ki} = {{{alphabet_i}}} → "
                f"K{ki}[{pos}] = '{out_char}'"
            )
        else:
            if char not in active_key:
                steps.append({
                    'i': '-',
                    'char': char,
                    'rotor_pos': ki,
                    'active_key': f'K{ki}',
                    'active_key_str': active_key,
                    'alphabet_i': alphabet_i,
                    'pos_in': '-',
                    'output': char,
                    'formula': f"'{char}' tidak ditemukan di K{ki} = {{{active_key}}}, dilewati"
                })
                result_chars.append(char)
                continue
            pos = active_key.index(char)
            out_char = alphabet_i[pos]
            formula = (
                f"'{char}' = posisi {pos} di K{ki} = {{{active_key}}} → "
                f"alfabet K{ki}[{pos}] = '{out_char}'"
            )

        steps.append({
            'i': char_index,
            'char': char,
            'rotor_pos': ki,
            'active_key': f'K{ki}',
            'active_key_str': active_key,
            'alphabet_i': alphabet_i,
            'pos_in': pos,
            'output': out_char,
            'formula': formula
        })
        result_chars.append(out_char)
        rotor_pos += 1
        char_index += 1

    return {
        'result': ''.join(result_chars),
        'steps': steps,
        'keys': keys,
        'alphabets': alphabets,
        'n_keys': n_keys,
        'start_pos': start_pos,
    }

# ─────────────────────────────────────────────
# ROUTES
# ─────────────────────────────────────────────
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/calculate', methods=['POST'])
def calculate():
    data = request.json
    cipher = data.get('cipher')
    text = data.get('text', '').strip()
    mode = data.get('mode', 'encrypt')
    if not text:
        return jsonify({'error': 'Teks input tidak boleh kosong.'})
    try:
        if cipher == 'vigenere':
            key = data.get('key', '').strip()
            if not key or not key.isalpha():
                return jsonify({'error': 'Key harus berupa huruf dan tidak boleh kosong.'})
            result = vigenere_steps(text, key, mode)

        elif cipher == 'affine':
            a = int(data.get('a', 1))
            b = int(data.get('b', 0))
            result = affine_steps(text, a, b, mode)

        elif cipher == 'playfair':
            key = data.get('key', '').strip()
            if not key:
                return jsonify({'error': 'Key tidak boleh kosong.'})
            result = playfair_steps(text, key, mode)

        elif cipher == 'hill':
            matrix_str = data.get('matrix', '').strip()
            if not matrix_str:
                return jsonify({'error': 'Matriks kunci tidak boleh kosong.'})
            km = parse_matrix(matrix_str)
            result = hill_steps(text, km, mode)

        elif cipher == 'enigma':
            keys_str = data.get('keys_str', '')
            start_pos = int(data.get('start_pos', 0))
            if not keys_str.strip():
                return jsonify({'error': 'Kunci rotor tidak boleh kosong.'})
            result = enigma_rotor_steps(text, keys_str, start_pos, mode)

        else:
            return jsonify({'error': 'Cipher tidak dikenal.'})

        return jsonify({'ok': True, 'mode': mode, **result})

    except Exception as e:
        return jsonify({'error': str(e)})

if __name__ == '__main__':
    app.run(debug=True)