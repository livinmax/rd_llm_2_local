"""Shared CPU lock so indexing waits while the model is answering."""

import asyncio

cpu_lock = asyncio.Lock()
