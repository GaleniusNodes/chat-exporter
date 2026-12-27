import asyncio
import unittest
from unittest.mock import AsyncMock, patch

from test_export import _make_channel, _make_message

import chat_exporter
from chat_exporter.ext.cache import cache, cache_scope, clear_cache


class RenderCacheTests(unittest.IsolatedAsyncioTestCase):
    def tearDown(self):
        clear_cache()

    async def test_false_results_are_cached_but_exceptions_are_retried(self):
        calls = []

        @cache()
        async def lookup(url):
            calls.append(url)
            if len(calls) == 1:
                raise RuntimeError("try again")
            return False

        with self.assertRaises(RuntimeError):
            await lookup("asset")
        self.assertFalse(await lookup("asset"))
        self.assertFalse(await lookup("asset"))
        self.assertEqual(len(calls), 2)
        lookup.clear_cache()
        self.assertFalse(await lookup("asset"))
        self.assertEqual(len(calls), 3)

    async def test_keys_do_not_alias_across_functions_or_named_arguments(self):
        def make_lookup(label):
            @cache()
            async def lookup(*args, **kwargs):
                return label, args, kwargs

            return lookup

        first = make_lookup(1)
        self.assertEqual(await first("input"), (1, ("input",), {}))
        second = make_lookup(2)
        self.assertEqual(await second("input"), (2, ("input",), {}))
        self.assertEqual(await first("name", "input"), (1, ("name", "input"), {}))
        self.assertEqual(await first(name="input"), (1, (), {"name": "input"}))

    async def test_nested_failed_scope_restores_outer_entries(self):
        @cache()
        async def lookup(name):
            return object()

        outer = await lookup("x")
        with self.assertRaises(RuntimeError):
            with cache_scope():
                inner = await lookup("x")
                self.assertIsNot(outer, inner)
                raise RuntimeError("render failed")
        self.assertIs(outer, await lookup("x"))
        with cache_scope():
            self.assertIsNot(inner, await lookup("x"))

    async def test_overlapping_exports_keep_their_own_cache_until_completion(self):
        @cache()
        async def lookup(name):
            return object()

        values = []
        first_started = asyncio.Event()
        second_finished = asyncio.Event()

        async def collect(*args):
            initial = await lookup("shared")
            values.append(initial)
            if len(values) == 1:
                first_started.set()
                await second_finished.wait()
            self.assertIs(initial, await lookup("shared"))
            return "", {}

        async def export():
            return await chat_exporter.raw_export(_make_channel(), [_make_message()], raise_exceptions=True)

        with patch("chat_exporter.construct.transcript.gather_messages", new=AsyncMock(side_effect=collect)):
            first = asyncio.create_task(export())
            await asyncio.wait_for(first_started.wait(), timeout=5)
            try:
                await export()
            finally:
                second_finished.set()
            await first

        self.assertEqual(len(values), 2)
        self.assertIsNot(values[0], values[1])
        self.assertNotIn(await lookup("shared"), values)
