# Vector Search — Connection, DNS, or TLS Failure Incident

---

## Overview

Clients cannot reach the vector service because of **DNS** misconfiguration, **wrong region** hostname, **TLS** name mismatch, **private link** without a correct **private DNS zone**, or **network security** blocking egress from **AKS** to **Azure AI Search** or a **Qdrant** load balancer. Symptoms often surface as **502/503** at **APIM**, **`SocketException`** / **`No such host`** in **AKS**, or **TLS handshake** errors rather than a JSON error body from search.

---

## Symptoms

- **Intermittent** failures only from certain node pools, namespaces, or regions.
- **Works** when using an IP or a jump host, but **fails** from pod network with hostname.
- **Private endpoint** enabled but **public** DNS still resolves to the public IP from inside the VNet.

---

## Log samples

```
2026-05-22T09:15:00Z [search-client] host=xxx.search.windows.net error=javax.net.ssl.SSLHandshakeException: PKIX path building failed
```

```
2026-05-22T09:15:01Z [search-client] host=xxx.privatelink.search.windows.net error=UnknownHostException
```

---

## Root cause analysis

### Primary causes

1. **Missing** or **unlinked** private DNS zone for `privatelink.search.windows.net` (Azure AI Search).
2. **Corporate** DNS forwarder not forwarding required zones to Azure DNS.
3. **Proxy** or **egress firewall** blocking HTTPS to the search endpoint or Qdrant port.
4. **Wrong** TLS trust store in the container image (custom CA for inspection not injected).
5. **Typo** in connection string / `AZURE_SEARCH_ENDPOINT` in **ConfigMap** or **Key Vault** reference.

---

## Troubleshooting steps

1. From a failing pod: `nslookup` / `Resolve-DnsName` against the search hostname.

2. **TLS**: `openssl s_client -connect host:443 -servername host` (follow your security process).

3. For **Azure AI Search** with private link: verify **private endpoint**, **DNS zone** association, and **VNet link** on the private DNS zone.

4. Review **NSG**, **Azure Firewall**, or **third-party** egress rules for **443** (and any custom Qdrant port).

5. Compare **curl** from a jump box on the same VNet vs from **AKS** pod network.

---

## Resolution actions

### Short-term

- Fix DNS / firewall / TLS trust; correct the URL in configuration and redeploy.

### Long-term

- **IaC** for private link + DNS; document required **egress** and **FQDNs** per cluster; automated smoke tests from a **canary** deployment.

---

## Related files

- `vector_search_403_forbidden_rbac_or_network_incident.md`
- `vector_search_healthy_service_baseline.md`
- `apim_502_bad_gateway_upstream_unreachable_incident.md` (when search never answers and APIM surfaces 502)

**Connection / DNS / TLS** incidents for **vector search**.
