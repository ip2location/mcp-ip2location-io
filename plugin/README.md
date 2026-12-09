# IP2Location plugin

A Cursor plugin for IP geolocation and proxy detection. It adds:

- The hosted IP2Location.io MCP server (`https://mcp.ip2location.io/`)
- A project rule for the IP2Location.io API and the official BIN libraries
- A skill with the same guidance

## What you need

An IP2Location.io API key. It is required: the hosted MCP server rejects
requests that do not send one. A free key gives 50,000 queries a month:
https://www.ip2location.io/sign-up

## MCP server

The plugin connects to the hosted endpoint over streamable HTTP and sends
your key in the `X-API-Key` header. The `X-API-Key` header is required on
every request. `IP2LOCATION_API_KEY` is declared as a required plugin
variable in `plugin.json` and `.cursor-plugin/plugin.json`, and
`.mcp.json` passes it as `${IP2LOCATION_API_KEY}`. Set it when you enable
the plugin. Do not commit the key.

The server exposes one tool, `get_geolocation`. Give it one IPv4 or IPv6
address, or several separated by commas, spaces or new lines.

Docs: https://www.ip2location.io/mcp-server
Source: https://github.com/ip2location/mcp-ip2location-io

To run the server locally instead:

```json
{
  "mcpServers": {
    "ip2locationio": {
      "command": "uvx",
      "args": ["mcp-ip2location-io"],
      "env": { "IP2LOCATION_API_KEY": "YOUR_API_KEY" }
    }
  }
}
```

Python 3.13 or later is required for the local server.

## Rule

`rules/ip2location.mdc` tells Cursor how to call the API (the working
endpoint is `https://api.ip2location.io/`, there is no `/v1/` path), how
to handle keys, plans, proxy fields and official SDKs, and how to use
offline IP2Location and IP2Proxy BIN databases.

The rule's doc links point to the published agent docs:

- https://www.ip2location.io/llms-full.txt
- https://www.ip2location.io/ip2location-documentation
- https://www.ip2location.io/openapi.yaml
- https://www.ip2location.com/llms.txt
- https://lite.ip2location.com/llms.txt
- https://lite.ip2location.com/llms-full.txt

## License

MIT
