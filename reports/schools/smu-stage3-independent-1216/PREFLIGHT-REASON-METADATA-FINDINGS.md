# PREFLIGHT REASON METADATA FINDINGS

Original reviewer JSON SHA256: `89b4b4db2eb3f8a7140943d31fe4cf748b3157f4588a1275ad9586582afb7631`.

```json
{
  "status": "REQUIRES_AUTHOR_RECONCILIATION_BEFORE_NATIVE_DRAW",
  "reviewer": "codex-smu-independent-1215",
  "source_worker": "codex-smu-source-author-20261215",
  "register_sha256": "33b9458928ff021fc3cac9796a8a2008fa1daf0af8f7b5ae617f05def76aa3b9",
  "cases": [
    {
      "pi": "Hwee Pink Tan",
      "finding": "Current selected access outcome mislabeled search_no_eligible_site",
      "reason_code": "host_blocked_by_robots",
      "reason_type": "search_no_eligible_site",
      "upstream_audit_reason": "robots.txt disallows the only candidate site; no Wayback capture",
      "row_sha256": "df81631a83adadf973557b75679653e457f00c0069735543d513ee92a946fd66"
    },
    {
      "pi": "Arunesh Sinha",
      "finding": "Current selected access outcome mislabeled search_no_eligible_site",
      "reason_code": "host_blocked_by_robots",
      "reason_type": "search_no_eligible_site",
      "upstream_audit_reason": "only the department profile exists; it links no homepage or lab site",
      "row_sha256": "12936e149ccfd7f8665116d71dc4ddbccf45f1ab9074180e810385a3813c4170"
    },
    {
      "pi": "Jing Jiang",
      "finding": "Current selected access outcome mislabeled search_no_eligible_site",
      "reason_code": "host_access_blocked",
      "reason_type": "search_no_eligible_site",
      "upstream_audit_reason": "no homepage or lab site at any source checked",
      "row_sha256": "52dd584f70a3b0f3855d4b20ae1cced32429ad68e48feab9fca70eac66530abb"
    },
    {
      "pi": "Ee Peng LIM",
      "finding": "Current selected access outcome mislabeled search_no_eligible_site",
      "reason_code": "host_access_blocked",
      "reason_type": "search_no_eligible_site",
      "upstream_audit_reason": "only the department profile exists; it links no homepage or lab site",
      "row_sha256": "3e157a8087ac0f703bddc3dea9603017cb4847a99dc8b3ed0705c61f2a5dba62"
    }
  ],
  "upstream_field_caveat": "Native code deliberately retains upstream_audit_reason as prior-source provenance. Keeping that text is appropriate when explicitly marked historical; it must not override current source-bound reason. The actionable semantic type error is independent of whether this prior text is moved or clearly labeled.",
  "native_audit_drawn": false,
  "source_decisions_authored": false
}
```
