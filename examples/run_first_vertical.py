import asyncio
from pathlib import Path

from ars.interpreter import Interpreter
from ars.lexer import Lexer
from ars.parser import Parser


async def main():
    source = Path("examples/first_vertical.ars").read_text(encoding="utf-8")

    tokens = Lexer(source).tokenize()
    program = Parser(tokens).parse_program()

    interpreter = Interpreter()
    await interpreter.evaluate(program)


if __name__ == "__main__":
    asyncio.run(main())
