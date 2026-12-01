"""Модуль ассемблера для УВМ (Вариант 10). Этап 2: машинный код."""

import argparse
import csv
from pathlib import Path

OP_LOAD_CONST = 0
OP_READ_MEM = 1
OP_POW = 3
OP_WRITE_MEM = 4

ARGS_TWO = 2
ARGS_THREE = 3
ARGS_FOUR = 4
CMD_SIZE_BYTES = 7

SHIFT_B = 3
SHIFT_C_STD = 14
SHIFT_D_WRITE = 25
SHIFT_C_POW = 19
SHIFT_D_POW = 30
SHIFT_E_POW = 41


def parse_load_const(args: list[str]) -> dict[str, int]:
    """Разбирает команду загрузки константы (A=0)."""
    if len(args) != ARGS_TWO:
        raise ValueError("load_const требует 2 аргумента: B, C")
    arg_b, arg_c = args
    return {"A": OP_LOAD_CONST, "B": int(arg_b), "C": int(arg_c)}


def parse_read_mem(args: list[str]) -> dict[str, int]:
    """Разбирает команду чтения значения из памяти (A=1)."""
    if len(args) != ARGS_TWO:
        raise ValueError("read_mem требует 2 аргумента: B, C")
    arg_b, arg_c = args
    return {"A": OP_READ_MEM, "B": int(arg_b), "C": int(arg_c)}


def parse_write_mem(args: list[str]) -> dict[str, int]:
    """Разбирает команду записи значения в память (A=4)."""
    if len(args) != ARGS_THREE:
        raise ValueError("write_mem требует 3 аргумента: B, C, D")
    arg_b, arg_c, arg_d = args
    return {
        "A": OP_WRITE_MEM,
        "B": int(arg_b),
        "C": int(arg_c),
        "D": int(arg_d),
    }


def parse_pow(args: list[str]) -> dict[str, int]:
    """Разбирает бинарную операцию pow() (A=3)."""
    if len(args) != ARGS_FOUR:
        raise ValueError("pow требует 4 аргумента: B, C, D, E")
    arg_b, arg_c, arg_d, arg_e = args
    return {
        "A": OP_POW,
        "B": int(arg_b),
        "C": int(arg_c),
        "D": int(arg_d),
        "E": int(arg_e),
    }


PARSERS = {
    "load_const": parse_load_const,
    "read_mem": parse_read_mem,
    "write_mem": parse_write_mem,
    "pow": parse_pow,
}


def encode_load_const(instr: dict[str, int]) -> bytes:
    """Кодирует команду load_const в 7 байт."""
    val = instr.get("A", 0)
    val |= instr.get("B", 0) << SHIFT_B
    val |= instr.get("C", 0) << SHIFT_C_STD
    return val.to_bytes(CMD_SIZE_BYTES, "little")


def encode_read_mem(instr: dict[str, int]) -> bytes:
    """Кодирует команду read_mem в 7 байт."""
    val = instr.get("A", 0)
    val |= instr.get("B", 0) << SHIFT_B
    val |= instr.get("C", 0) << SHIFT_C_STD
    return val.to_bytes(CMD_SIZE_BYTES, "little")


def encode_write_mem(instr: dict[str, int]) -> bytes:
    """Кодирует команду write_mem в 7 байт."""
    val = instr.get("A", 0)
    val |= instr.get("B", 0) << SHIFT_B
    val |= instr.get("C", 0) << SHIFT_C_STD
    val |= instr.get("D", 0) << SHIFT_D_WRITE
    return val.to_bytes(CMD_SIZE_BYTES, "little")


def encode_pow(instr: dict[str, int]) -> bytes:
    """Кодирует команду pow в 7 байт."""
    val = instr.get("A", 0)
    val |= instr.get("B", 0) << SHIFT_B
    val |= instr.get("C", 0) << SHIFT_C_POW
    val |= instr.get("D", 0) << SHIFT_D_POW
    val |= instr.get("E", 0) << SHIFT_E_POW
    return val.to_bytes(CMD_SIZE_BYTES, "little")


ENCODERS = {
    OP_LOAD_CONST: encode_load_const,
    OP_READ_MEM: encode_read_mem,
    OP_WRITE_MEM: encode_write_mem,
    OP_POW: encode_pow,
}


def assemble_to_ir(source_path: Path) -> list[dict[str, int]]:
    """Читает CSV-файл и преобразует команды в список словарей."""
    ir_program: list[dict[str, int]] = []
    with source_path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.reader(file)
        for line_num, row in enumerate(reader, start=1):
            clean_row = [cell.strip() for cell in row if cell.strip()]
            if not clean_row:
                continue
            mnemonic, *args = clean_row
            if mnemonic not in PARSERS:
                raise ValueError(
                    f"Строка {line_num}: неизвестная команда '{mnemonic}'"
                )
            ir_program.append(PARSERS[mnemonic](args))
    return ir_program


def assemble_to_bytes(ir_program: list[dict[str, int]]) -> list[bytes]:
    """Преобразует промежуточное представление в список 7-байтовых команд."""
    machine_code: list[bytes] = []
    for instr in ir_program:
        opcode = instr.get("A", -1)
        machine_code.append(ENCODERS[opcode](instr))
    return machine_code


def format_bytes_line(cmd_bytes: bytes) -> str:
    """Форматирует последовательность байтов в виде '0x28, 0x0C, ...'."""
    return ", ".join(f"0x{byte:02X}" for byte in cmd_bytes)


def main() -> None:
    """Точка входа CLI-приложения ассемблера."""
    parser = argparse.ArgumentParser(description="Ассемблер УВМ (Вариант 10)")
    parser.add_argument("source", type=Path, help="Путь к исходному CSV")
    parser.add_argument("output", type=Path, help="Путь к выходному BIN")
    parser.add_argument(
        "--test", action="store_true", help="Режим тестирования"
    )
    args = parser.parse_args()

    ir_program = assemble_to_ir(args.source)
    machine_code = assemble_to_bytes(ir_program)

    args.output.write_bytes(b"".join(machine_code))
    print(f"Число ассемблированных команд: {len(machine_code)}")

    if args.test:
        for cmd_bytes in machine_code:
            print(format_bytes_line(cmd_bytes))


if __name__ == "__main__":
    main()
