import unittest

from fastmcp import Client

import server


class ToolAnnotationTests(unittest.IsolatedAsyncioTestCase):
    async def test_all_tools_have_explicit_annotations(self):
        read_tools = {
            "list_projects",
            "get_project",
            "list_todo_lists",
            "get_todo_list",
            "list_todo_items",
            "list_messages",
            "get_message",
            "list_comments",
            "list_todo_comments",
            "list_people",
            "get_person",
            "get_current_person",
            "list_milestones",
            "list_time_entries",
        }
        # Tuple order is read-only, destructive, idempotent, open-world.
        expected = {
            **dict.fromkeys(read_tools, (True, False, True, False)),
            "create_todo_item": (False, False, False, False),
            "update_todo_item": (False, True, True, False),
            "complete_todo_item": (False, False, True, False),
            "uncomplete_todo_item": (False, False, True, False),
            "create_message": (False, True, False, False),
            "create_comment": (False, True, False, False),
            "complete_milestone": (False, False, True, False),
            "uncomplete_milestone": (False, False, True, False),
            "create_time_entry": (False, False, False, False),
        }
        async with Client(server.mcp) as mcp_client:
            tools = await mcp_client.list_tools()

        self.assertEqual(len(tools), 23)
        self.assertEqual({tool.name for tool in tools}, set(expected))
        for tool in tools:
            with self.subTest(tool=tool.name):
                annotations = tool.annotations
                self.assertIsNotNone(annotations)
                values = (
                    annotations.readOnlyHint,
                    annotations.destructiveHint,
                    annotations.idempotentHint,
                    annotations.openWorldHint,
                )
                for value in values:
                    self.assertIsInstance(value, bool)
                self.assertEqual(values, expected[tool.name])
