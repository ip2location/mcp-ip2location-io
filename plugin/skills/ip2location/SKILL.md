---
name: ip2location
description: Use when the task involves IP geolocation, finding the country or city of an IP address, detecting proxies, VPNs, Tor or data center IPs, or calling the IP2Location.io API or IP2Location and IP2Proxy databases. Covers the API endpoint, keys, plans, errors, SDKs and offline BIN databases.
---

## IP geolocation and proxy detection (IP2Location)

This project uses IP2Location for IP geolocation and proxy detection. Follow
these notes when writing or changing code that looks up IP addresses.

### Pick the right option

- Online lookups: the IP2Location.io REST API, `GET https://api.ip2location.io/?ip={IP}`.
  There is no `/v1/` path. Use this unless the code must work offline or at very high volume.
- Offline lookups: an IP2Location BIN database with the official library for the language
  (geolocation), and an IP2Proxy BIN database (proxy detection). Free LITE editions exist
  for both. Do not commit database files to the repo.

### API rules

- Read the key from the `IP2LOCATION_IO_API_KEY` environment variable. Never hard-code it
  and never send it to the browser. Call the API from server-side code.
- Send the key as `Authorization: Bearer <key>`. The `key` query parameter also works.
- With no key the API allows 1,000 queries a day. A free key gives 50,000 a month.
- Optional parameters: `format=json|xml`, `lang=<code>` (Plus and Security plans only).
- Errors come back as `{"error":{"error_code":N,"error_message":"..."}}`. Handle at least
  10000 (invalid key, HTTP 401), 10001 (invalid IP, 400), 10006 (insufficient credits, 402)
  and 10007 (keyless quota exceeded, 429). Set a short timeout and fail open or closed on
  purpose, not by accident.
- `asn` is a string. `time_zone` is a UTC offset such as `-08:00`. Unknown values are often `-`.
- For more than one IP, use the Bulk API: `POST https://bulk.ip2location.io/?format=json`
  with up to 1,000 IPs per request (paid plans).
- SDKs: Python `ip2location-io`, Node.js `ip2location-io-nodejs`, PHP
  `ip2location/ip2location-io-php`, Go `github.com/ip2location/ip2location-io-go`, Swift
  `https://github.com/ip2location/ip2location-swift.git` (Swift Package Manager).

### Proxy detection rules

- On the Free and Starter plans `is_proxy` only covers public proxies. VPN detection needs
  Plus or above. The `proxy` object and `fraud_score` need the Security plan.
- `is_proxy` is `false` for plain data center addresses. Check `proxy.is_data_center` or
  `usage_type == "DCH"` when hosting or cloud traffic matters.
- Treat proxy results as one risk signal. Do not lock users out on that alone.

### Offline database rules

- Use the IPv6 BIN (for example `IP2LOCATION-LITE-DB1.IPV6.BIN`) to answer both IPv4 and
  IPv6 queries. One IP2Proxy BIN covers both.
- Python: `pip install IP2Location IP2Proxy`. Node.js: `npm install ip2location-nodejs ip2proxy-nodejs`.
  PHP: `composer require ip2location/ip2location-php`. Go: `github.com/ip2location/ip2location-go/v9`.
  Rust: the `ip2location` crate (`ip2location = "0.6"`) is a partner library maintained by its
  third-party owner (https://github.com/marirs/rust-ip2location); it reads IP2Location and IP2Proxy BINs.
- Open the database once at startup and reuse it. Do not reopen it per request.
- LITE databases: sign up first at https://www.ip2location.com/register?id=lite,
  then download from https://download.ip2location.com/lite/ (for example
  `curl -fsSLO https://download.ip2location.com/lite/IP2LOCATION-LITE-DB1.IPV6.BIN.ZIP`,
  then check it against the `.md5` file next to it). Only DB1 is in that folder.
- For every other LITE or commercial file, download with
  `https://www.ip2location.com/download?token=$IP2LOCATION_TOKEN&file=<CODE>` and follow
  redirects (`curl -L`). Keep the token in an environment variable.
- Cache downloaded files; do not fetch them on every build or test run.
- LITE databases need visible attribution. DB1, DB11, PX1, PX10 and ASN LITE are under
  CC BY-SA 4.0; the others use the IP2Location LITE License Agreement v1.1
  (https://lite.ip2location.com/terms-of-use).

### References

- API reference: https://www.ip2location.io/llms-full.txt
- API documentation: https://www.ip2location.io/ip2location-documentation
- OpenAPI spec: https://www.ip2location.io/openapi.yaml
- Databases and libraries: https://www.ip2location.com/llms.txt
- LITE databases: https://lite.ip2location.com/llms.txt

### Quick check

To confirm the API works before writing code, run:

```bash
curl "https://api.ip2location.io/?ip=8.8.8.8"
```

This needs no key. It should return JSON with `"country_code": "US"`.
