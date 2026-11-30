import asyncio
import httpx
from mcp.server.fastmcp import FastMCP
from api import app
mcp=FastMCP('synthetic-supply-chain')
async def read(path):
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://enterprise') as client:
        response=await client.get(path)
        response.raise_for_status()
        return response.json()
@mcp.tool()
async def get_order(order_id:str)->dict:
    return await read('/orders/'+order_id)
@mcp.tool()
async def get_risk(order_id:str)->dict:
    return await read('/orders/'+order_id+'/risk')
if __name__=='__main__': mcp.run(transport='stdio')
