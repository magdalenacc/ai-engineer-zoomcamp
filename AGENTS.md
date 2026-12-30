Talk to the user in Polish. Everything committed to this repo is in English: code, docs, commit messages. Exceptions: the code and output of one-shot/, and Polish test data that checks UTF-8 handling.

This repo is public. Never commit private names, paths or notes; use made-up ones in examples and tests.

Tasks are GitHub issues. "#3" means issue 3, not task 3 in the plan: the numbers differ.

one-shot/ is a finished comparison baseline. Do not change its code.

In with-chat-assistant/ run everything through uv, from that directory:
uv sync
uv run pytest

Documents:
with-chat-assistant/docs/process.md: read before implementing an issue or changing the plan or the spec.
