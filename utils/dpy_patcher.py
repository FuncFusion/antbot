import inspect
import re
import textwrap
from pathlib import Path

import discord

START = "    # === GETFETCH PATCH START ==="
END = "    # === GETFETCH PATCH END ==="


def patch_class(cls: type, code: str) -> None:
    file_path = inspect.getsourcefile(cls)
    if not file_path:
        raise RuntimeError(f"Could not locate source file for {cls}")

    path = Path(file_path)
    content = path.read_text(encoding="utf-8")

    start = f"    # === GETFETCH PATCH START: {cls.__qualname__} ==="
    end = f"    # === GETFETCH PATCH END: {cls.__qualname__} ==="

    body = textwrap.indent(textwrap.dedent(code).strip("\n"), "    ")
    block = f"{start}\n{body}\n{end}"

    pattern = re.compile(
        rf"^{re.escape(start)}.*?^{re.escape(end)}$",
        re.MULTILINE | re.DOTALL,
    )
    if pattern.search(content):
        new_content = pattern.sub(lambda _: block, content, count=1)
        action = "Updated"
    else:
        class_def = re.compile(
            rf"^(class\s+{re.escape(cls.__name__)}\b[^\n]*:\n)",
            re.MULTILINE,
        )
        new_content, count = class_def.subn(rf"\1{block}\n", content, count=1)
        if count == 0:
            raise RuntimeError(f"Could not find `class {cls.__name__}` in {path}")
        action = "Patched"

    path.write_text(new_content, encoding="utf-8")
    print(f"[{action}] {cls.__qualname__} in {path}")


PATCHES: dict[type, str] = {
    discord.Guild: """
        async def getfetch_channel(self, channel_id: int, /):
            return self.get_channel(channel_id) or await self.fetch_channel(channel_id)

        async def getfetch_member(self, user_id: int, /):
            return self.get_member(user_id) or await self.fetch_member(user_id)
    """,
    discord.Client: """
        async def getfetch_guild(self, id: int, /):
            return self.get_guild(id) or await self.fetch_guild(id)

        async def getfetch_channel(self, id: int, /):
            return self.get_channel(id) or await self.fetch_channel(id)

        async def getfetch_user(self, user_id: int, /):
            return self.get_user(user_id) or await self.fetch_user(user_id)
    """,
}

if __name__ == "__main__":
    for target_cls, patch_code in PATCHES.items():
        patch_class(target_cls, patch_code)
