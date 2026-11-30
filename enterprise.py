"""Read-only MCP client; MCP server calls the enterprise HTTP API."""
import asyncio, os, sys, json
from pathlib import Path

async def fetch_async(order_id, db_path):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    env={**os.environ,'FDE_DB':str(db_path)}
    params=StdioServerParameters(command=sys.executable,args=[str(Path(__file__).with_name('mcp_server.py'))],env=env)
    async with stdio_client(params) as (reader,writer):
        async with ClientSession(reader,writer) as session:
            await session.initialize()
            names=[t.name for t in (await session.list_tools()).tools]
            if 'get_order' not in names: raise RuntimeError('Required MCP tool missing')
            result=await session.call_tool('get_order',{'order_id':order_id})
            if result.isError: raise RuntimeError('Enterprise MCP call failed')
            return json.loads(result.content[0].text)

def fetch(order_id,db_path):
    return asyncio.run(fetch_async(order_id,db_path))
