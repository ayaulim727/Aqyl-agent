"""Генератор «грязного» списка учеников + эталон ошибок (seed фиксирован)."""
import json
import random
import sys
from pathlib import Path

import pandas as pd

SEED = 42
N_BASE = 280
N_DUP = 35

FIRST_M = ["Аскар", "Нурлан", "Данияр", "Ерлан", "Тимур", "Алихан", "Бауыржан", "Максим", "Артём", "Иван", "Дмитрий", "Санжар"]
FIRST_F = ["Айгерим", "Дана", "Томирис", "Мадина", "Алия", "Асель", "Динара", "Анна", "Мария", "Екатерина", "Аружан", "Зарина"]
LAST = ["Ахметов", "Серикбаев", "Нурпеисов", "Касымов", "Иванов", "Петров", "Смагулов", "Жумабаев", "Оспанов", "Ким", "Тулеуов", "Байжанов", "Омаров", "Сулейменов"]
MID_M = ["Аскарович", "Нурланович", "Ерланович", "Серикович", "Иванович", "Бауыржанович"]
MID_F = ["Аскаровна", "Нурлановна", "Ерлановна", "Сериковна", "Ивановна", "Бауыржановна"]
CLASSES = ["5А", "5Б", "6А", "6Б", "7А", "7Б", "8А", "9А", "10А", "11А"]
OPS = ["701", "702", "705", "707", "747", "775", "776", "777", "778"]


def clean_phone(d: str) -> str:
    return f"+7 {d[:3]} {d[3:6]} {d[6:8]} {d[8:]}"


def dirty_phone(d: str, rng: random.Random) -> str:
    f = rng.randrange(6)
    a, b, c, e = d[:3], d[3:6], d[6:8], d[8:]
    return [
        f"8{d}",
        f"+7{d}",
        f"8 ({a}) {b}-{c}-{e}",
        f"+7 ({a}) {b} {c} {e}",
        f"7{d}",
        f"{a}-{b}-{c}-{e}",
    ][f]


def dirty_name(n: str, rng: random.Random) -> str:
    f = rng.randrange(5)
    if f == 0:
        return n.upper()
    if f == 1:
        return n.lower()
    if f == 2:
        return "  " + n.replace(" ", "   ") + " "
    if f == 3:
        return n.replace(" ", "  ")
    return n


def typo(n: str, rng: random.Random) -> str:
    i = rng.randrange(2, len(n) - 2)
    return n[:i] + n[i + 1:]  # пропуск одной буквы


def main(out_dir: Path) -> None:
    rng = random.Random(SEED)
    base = []
    for i in range(N_BASE):
        fem = rng.random() < 0.5
        last = rng.choice(LAST)
        first = rng.choice(FIRST_F if fem else FIRST_M)
        mid = rng.choice(MID_F if fem else MID_M)
        name = f"{last} {first} {mid}"
        digits = rng.choice(OPS) + "".join(str(rng.randrange(10)) for _ in range(7))
        base.append({"name": name, "digits": digits, "cls": rng.choice(CLASSES)})
    # уникальность по (имя, телефон) в базе
    seen, uniq = set(), []
    for b in base:
        k = (b["name"], b["digits"])
        if k not in seen:
            seen.add(k)
            uniq.append(b)
    base = uniq

    rows = []  # итоговые строки до перемешивания
    for i, b in enumerate(base):
        rows.append({"src": i, "dup": False, **b})
    dup_src = rng.sample(range(len(base)), N_DUP)
    for s in dup_src:
        b = base[s]
        name = typo(b["name"], rng) if rng.random() < 0.5 else b["name"]
        rows.append({"src": s, "dup": True, "name": name, "digits": b["digits"], "cls": b["cls"]})
    rng.shuffle(rows)
    # дубликатом считается строка, идущая позже оригинала
    first_seen = {}
    for r in rows:
        if r["src"] in first_seen:
            r["dup"] = True
        else:
            first_seen[r["src"]] = True
            r["dup"] = False

    # битые телефоны (не исправляются, а только сообщаются)
    in_dup = {r["src"] for r in rows if r["dup"]}
    eligible = [i for i, r in enumerate(rows) if r["src"] not in in_dup]
    bad_idx = set(rng.sample(eligible, 8))
    out, truth_rows = [], []
    for i, r in enumerate(rows):
        bad = i in bad_idx
        if bad:
            phone = r["digits"][:rng.randrange(5, 9)]
            exp_phone = None
        else:
            phone = dirty_phone(r["digits"], rng)
            exp_phone = clean_phone(r["digits"])
        name = dirty_name(r["name"], rng)
        out.append({"ФИО": name, "Телефон": phone, "Класс": r["cls"]})
        truth_rows.append({
            "row": i + 2, "src": r["src"], "is_duplicate": r["dup"],
            "expected_name": " ".join(w.capitalize() for w in r["name"].split()),
            "expected_phone": exp_phone, "bad_phone": bad,
        })
    # пустые строки-мусор в конце
    df = pd.DataFrame(out)
    out_dir.mkdir(parents=True, exist_ok=True)
    df.to_excel(out_dir / "dirty_students.xlsx", index=False)
    truth = {
        "rows_total": len(df), "duplicates": sum(t["is_duplicate"] for t in truth_rows),
        "bad_phones": len(bad_idx), "rows": truth_rows,
    }
    (out_dir / "ground_truth.json").write_text(json.dumps(truth, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"rows={truth['rows_total']} duplicates={truth['duplicates']} bad_phones={truth['bad_phones']}")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("sample"))
