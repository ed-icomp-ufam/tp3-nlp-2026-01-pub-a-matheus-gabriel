"""Ponto de entrada do agente tutor: `python -m agent`."""

from __future__ import annotations

import asyncio

from agent.loop import TutorLoop


def main() -> None:
    loop = TutorLoop()
    asyncio.run(loop.run())


if __name__ == "__main__":
    main()
