import unittest
import xml.etree.ElementTree as ET
from unittest.mock import patch

import httpx
from fastmcp import Client

import server


class TodoCommentTests(unittest.IsolatedAsyncioTestCase):
    async def test_mcp_tool_reads_comments_by_todo_item_id(self):
        def respond(request):
            self.assertEqual(request.method, "GET")
            self.assertEqual(request.url.path, "/todo_items/42/comments.xml")
            return httpx.Response(
                200,
                text=(
                    '<comments type="array"><comment><id>7</id>'
                    "<body>Ready &amp; reviewed</body><author-name>Test Agent</author-name>"
                    "<created-at>2026-12-07T20:00:00Z</created-at></comment></comments>"
                ),
            )

        def client():
            return httpx.Client(
                base_url="https://basecamp.example",
                transport=httpx.MockTransport(respond),
            )

        with patch("server._client", side_effect=client):
            async with Client(server.mcp) as mcp_client:
                tools = {tool.name: tool for tool in await mcp_client.list_tools()}
                self.assertTrue(tools["list_todo_comments"].annotations.readOnlyHint)
                result = await mcp_client.call_tool("list_todo_comments", {"todo_item_id": 42})

        self.assertEqual(
            result.structured_content,
            {"result": [{
                "id": "7",
                "body": "Ready & reviewed",
                "author": "Test Agent",
                "created_at": "2026-12-07T20:00:00Z",
            }]},
        )

    @patch("server._get", return_value=ET.fromstring('<comments type="array"/>'))
    def test_empty_todo_and_existing_message_route(self, get):
        self.assertEqual(server.list_todo_comments(42), [])
        get.assert_called_once_with("/todo_items/42/comments.xml")
        get.reset_mock()
        self.assertEqual(server.list_comments(42), [])
        get.assert_called_once_with("/posts/42/comments.xml")

    @patch("server._get")
    def test_invalid_id_does_not_contact_basecamp(self, get):
        with self.assertRaises(ValueError):
            server.list_todo_comments(0)
        get.assert_not_called()

    @patch("server._get")
    def test_access_failure_is_not_returned_as_empty_comments(self, get):
        get.side_effect = httpx.HTTPStatusError(
            "Forbidden",
            request=httpx.Request("GET", "https://basecamp.example/todo_items/42/comments.xml"),
            response=httpx.Response(403),
        )
        with self.assertRaises(httpx.HTTPStatusError):
            server.list_todo_comments(42)
