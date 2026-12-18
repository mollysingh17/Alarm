from mcp.server import MCPServer

from .tools import ALL_TOOLS

server = MCPServer("notes")

for tool in ALL_TOOLS:
    server.add_tool(tool)


def main():
    server.run()


if __name__ == "__main__":
    main()