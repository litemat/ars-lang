import asyncio
from pathlib import Path
from time import perf_counter

from ars.interpreter import Interpreter
from ars.lexer import Lexer
from ars.parser import Parser


async def main():
    source = Path("examples/infrastructure_audit.ars").read_text(encoding="utf-8")

    start = perf_counter()

    lexer_start = perf_counter()
    tokens = Lexer(source).tokenize()
    lexer_end = perf_counter()

    parser_start = perf_counter()
    program = Parser(tokens).parse_program()
    parser_end = perf_counter()

    output = []
    interpreter = Interpreter(output=output.append)

    interpreter_start = perf_counter()
    await interpreter.evaluate(program)
    interpreter_end = perf_counter()

    end = perf_counter()

    print("\n--- ARS benchmark ---")
    print(f"lexer:       {(lexer_end - lexer_start) * 1000:.3f} ms")
    print(f"parser:      {(parser_end - parser_start) * 1000:.3f} ms")
    print(f"interpreter: " f"{(interpreter_end - interpreter_start) * 1000:.3f} ms")
    print(f"total:       {(end - start) * 1000:.3f} ms")

    print("\n--- program output ---")
    for line in output:
        print(line)


asyncio.run(main())
