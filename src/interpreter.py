"""Модуль интерпретатора для УВМ (Вариант 10). Этап 3: память и базовые команды."""

import argparse
import csv
from pathlib import Path

OP_LOAD_CONST = 0
OP_READ_MEM = 1
OP_WRITE_MEM = 4

CMD_SIZE = 7
WORD_SIZE = 4
MEM_SIZE = 4096

MASK_3 = 0x7
MASK_11 = 0x7FF
MASK_16 = 0xFFFF
MASK_22 = 0x3FFFFF

SHIFT_B = 3
SHIFT_C = 14
SHIFT_D = 25


def read_word(memory: bytearray, addr: int) -> int:
    """Читает 32-битное целое число из объединённой памяти."""
    chunk = bytes(memory[addr : addr + WORD_SIZE])
    return int.from_bytes(chunk, "little", signed=True)


def write_word(memory: bytearray, addr: int, value: int) -> None:
    """Записывает 32-битное целое число в объединённую память."""
    data = value.to_bytes(WORD_SIZE, "little", signed=True)
    memory[addr : addr + WORD_SIZE] = data


def decode_instruction(raw_bytes: bytes) -> dict[str, int]:
    """Декодирует 7 байт команды в промежуточное представление."""
    val = int.from_bytes(raw_bytes, "little")
    opcode = val & MASK_3
    if opcode == OP_LOAD_CONST:
        return {
            "A": opcode,
            "B": (val >> SHIFT_B) & MASK_11,
            "C": (val >> SHIFT_C) & MASK_22,
        }
    if opcode == OP_READ_MEM:
        return {
            "A": opcode,
            "B": (val >> SHIFT_B) & MASK_11,
            "C": (val >> SHIFT_C) & MASK_11,
        }
    if opcode == OP_WRITE_MEM:
        return {
            "A": opcode,
            "B": (val >> SHIFT_B) & MASK_11,
            "C": (val >> SHIFT_C) & MASK_11,
            "D": (val >> SHIFT_D) & MASK_16,
        }
    raise ValueError(f"Неизвестный код операции: {opcode}")


def exec_load_const(memory: bytearray, instr: dict[str, int]) -> None:
    """Выполняет команду A=0: mem[B] = C."""
    write_word(memory, instr["B"], instr["C"])


def exec_read_mem(memory: bytearray, instr: dict[str, int]) -> None:
    """Выполняет команду A=1: mem[B] = mem[C]."""
    val = read_word(memory, instr["C"])
    write_word(memory, instr["B"], val)


def exec_write_mem(memory: bytearray, instr: dict[str, int]) -> None:
    """Выполняет команду A=4: mem[mem[C] + D] = mem[B]."""
    val = read_word(memory, instr["B"])
    base_addr = read_word(memory, instr["C"])
    target_addr = base_addr + instr["D"]
    write_word(memory, target_addr, val)


EXECUTORS = {
    OP_LOAD_CONST: exec_load_const,
    OP_READ_MEM: exec_read_mem,
    OP_WRITE_MEM: exec_write_mem,
}


def run_program(binary_path: Path) -> bytearray:
    """Загружает бинарный код в память и выполняет цикл интерпретации."""
    program_bytes = binary_path.read_bytes()
    memory = bytearray(MEM_SIZE)
    prog_len = len(program_bytes)
    memory[0:prog_len] = program_bytes

    pc = 0
    while pc < prog_len:
        raw_cmd = bytes(memory[pc : pc + CMD_SIZE])
        instr = decode_instruction(raw_cmd)
        opcode = instr["A"]
        EXECUTORS[opcode](memory, instr)
        pc += CMD_SIZE
    return memory


def save_dump_csv(
    memory: bytearray, dump_path: Path, start_addr: int, end_addr: int
) -> None:
    """Сохраняет дамп диапазона памяти в CSV-файл."""
    with dump_path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["address", "value"])
        for addr in range(start_addr, end_addr + 1, WORD_SIZE):
            writer.writerow([addr, read_word(memory, addr)])


def main() -> None:
    """Точка входа CLI-приложения интерпретатора."""
    parser = argparse.ArgumentParser(description="Интерпретатор УВМ (Вар. 10)")
    parser.add_argument("binary", type=Path, help="Путь к бинарному файлу")
    parser.add_argument("dump", type=Path, help="Путь к CSV-файлу дампа")
    parser.add_argument(
        "--range",
        nargs=2,
        type=int,
        required=True,
        metavar=("START", "END"),
        help="Диапазон адресов памяти для дампа",
    )
    args = parser.parse_args()

    memory = run_program(args.binary)
    start_addr, end_addr = args.range
    save_dump_csv(memory, args.dump, start_addr, end_addr)
    print(f"Дамп памяти сохранён в {args.dump}")


if __name__ == "__main__":
    main()
