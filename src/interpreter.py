"""Модуль интерпретатора для УВМ (Вариант 10). Этап 4: АЛУ и pow()."""

import argparse
import csv
from pathlib import Path

OP_LOAD_CONST = 0
OP_READ_MEM = 1
OP_POW = 3
OP_WRITE_MEM = 4

CMD_SIZE = 7
WORD_SIZE = 4
MEM_SIZE = 4096

MASK_3 = 0x7
MASK_11 = 0x7FF
MASK_16 = 0xFFFF
MASK_22 = 0x3FFFFF

SHIFT_B = 3
SHIFT_C_STD = 14
SHIFT_D_WRITE = 25
SHIFT_C_POW = 19
SHIFT_D_POW = 30
SHIFT_E_POW = 41


def read_word(memory: bytearray, addr: int) -> int:
    """Читает 32-битное целое число из объединённой памяти."""
    chunk = bytes(memory[addr : addr + WORD_SIZE])
    return int.from_bytes(chunk, "little", signed=True)


def write_word(memory: bytearray, addr: int, value: int) -> None:
    """Записывает 32-битное целое число в объединённую память."""
    data = value.to_bytes(WORD_SIZE, "little", signed=True)
    memory[addr : addr + WORD_SIZE] = data


def decode_load_const(val: int) -> dict[str, int]:
    """Декодирует поля команды load_const (A=0)."""
    return {
        "A": OP_LOAD_CONST,
        "B": (val >> SHIFT_B) & MASK_11,
        "C": (val >> SHIFT_C_STD) & MASK_22,
    }


def decode_read_mem(val: int) -> dict[str, int]:
    """Декодирует поля команды read_mem (A=1)."""
    return {
        "A": OP_READ_MEM,
        "B": (val >> SHIFT_B) & MASK_11,
        "C": (val >> SHIFT_C_STD) & MASK_11,
    }


def decode_write_mem(val: int) -> dict[str, int]:
    """Декодирует поля команды write_mem (A=4)."""
    return {
        "A": OP_WRITE_MEM,
        "B": (val >> SHIFT_B) & MASK_11,
        "C": (val >> SHIFT_C_STD) & MASK_11,
        "D": (val >> SHIFT_D_WRITE) & MASK_16,
    }


def decode_pow(val: int) -> dict[str, int]:
    """Декодирует поля команды pow (A=3)."""
    return {
        "A": OP_POW,
        "B": (val >> SHIFT_B) & MASK_16,
        "C": (val >> SHIFT_C_POW) & MASK_11,
        "D": (val >> SHIFT_D_POW) & MASK_11,
        "E": (val >> SHIFT_E_POW) & MASK_11,
    }


DECODERS = {
    OP_LOAD_CONST: decode_load_const,
    OP_READ_MEM: decode_read_mem,
    OP_WRITE_MEM: decode_write_mem,
    OP_POW: decode_pow,
}


def decode_instruction(raw_bytes: bytes) -> dict[str, int]:
    """Декодирует 7 байт команды в промежуточное представление."""
    val = int.from_bytes(raw_bytes, "little")
    opcode = val & MASK_3
    if opcode not in DECODERS:
        raise ValueError(f"Неизвестный код операции: {opcode}")
    return DECODERS[opcode](val)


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


def exec_pow(memory: bytearray, instr: dict[str, int]) -> None:
    """Выполняет команду A=3: mem[E] = mem[mem[C]] ** mem[mem[D] + B]."""
    addr_op1 = read_word(memory, instr["C"])
    op1 = read_word(memory, addr_op1)

    base_addr_op2 = read_word(memory, instr["D"])
    op2 = read_word(memory, base_addr_op2 + instr["B"])

    result = int(op1**op2)
    write_word(memory, instr["E"], result)


EXECUTORS = {
    OP_LOAD_CONST: exec_load_const,
    OP_READ_MEM: exec_read_mem,
    OP_WRITE_MEM: exec_write_mem,
    OP_POW: exec_pow,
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
        EXECUTORS[instr["A"]](memory, instr)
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
