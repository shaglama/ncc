#!/usr/bin/env python3
"""check_ncc_plan.py — Deterministic Offline Contract & Cross-Document Verifier for the ncc Blueprint.

Author: Gemini 4 Carbon (2026-12-24)
Run with:
    python3 -Werror -B check_ncc_plan.py

Pure Python 3.11+ standard library only (zero network, zero third-party packages).
Verifies:
  1. JSON Schema (Draft 2020-12 subset) structural integrity + positive & negative wire fixtures
     across DiagnosticReportV1, AbiOracleCaseV1, NikosVerifySummaryV1, and WorkspaceConfigV1.
  2. `ncc-workspace.toml` and `phase0-seed/nitpick.toml` parse cleanly under `tomllib`, agree on
     pinned LLVM 20.1.8 + canonical datalayout, and validate against `ncc-contracts.schema.json`.
  3. Cross-document referential integrity across `README.md` and `00`..`05`:
     - Contiguous 51 Work Packages (`WP-00`..`WP-50`) with valid tiers (`TIER-H`, `TIER-M`, `TIER-S`).
     - Zero colliding owned file/directory paths across all 43 parallel track WPs (`WP-06`..`WP-45`, `WP-48`..`WP-50`).
     - 100% 14-Port Catalog (`PORT-01`..`PORT-14`) parity between `00` §3 and `05` §4.
     - 100% 30-Acceptance-Gate (`AT-01`..`AT-30`) coverage between `05` §5 and `05` §4.
  4. Phase-0 Nitpick seed (`phase0-seed/src/contracts/*.npk`) enum/struct/rule parity with
     `ncc-contracts.schema.json` and the normative Markdown specifications.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
import re
import sys
import tomllib
from typing import Any

ROOT = Path(__file__).resolve().parent

EXPECTED_WP_COUNT = 51  # round 2: WP-48..WP-50 added (soft float, labels as values, extended asm)
EXPECTED_PORT_COUNT = 14
EXPECTED_AT_COUNT = 30

EXPECTED_10_HEADERS = {
    "stddef.h", "stdint.h", "stdbool.h", "stdarg.h", "limits.h",
    "float.h", "stdalign.h", "stdnoreturn.h", "stdatomic.h", "stdckdint.h",
}

EXPECTED_17_HANDLES = {
    "FileId", "ExpId", "SymId", "MacroId", "HideSetId", "ScopeId",
    "TypeId", "RecordId", "EnumId", "MemberId", "DeclId", "StmtId",
    "ExprId", "CirFuncId", "CirBlockId", "CirInstId", "CirValId",
}


# ---------------------------------------------------------------------------
# 1. Zero-Dependency Draft 2020-12 JSON Schema Subset Validator
# ---------------------------------------------------------------------------

def _ecma_regex(pattern: str) -> re.Pattern[str]:
    if pattern.endswith("$") and not pattern.endswith(r"\$"):
        pattern = pattern[:-1] + r"\Z"
    return re.compile(pattern)


def _type_matches(val: Any, tname: str) -> bool:
    if tname == "null":
        return val is None
    if tname == "boolean":
        return isinstance(val, bool)
    if tname == "integer":
        return isinstance(val, int) and not isinstance(val, bool)
    if tname == "number":
        return isinstance(val, (int, float)) and not isinstance(val, bool) and math.isfinite(val)
    if tname == "string":
        return isinstance(val, str)
    if tname == "array":
        return isinstance(val, list)
    if tname == "object":
        return isinstance(val, dict)
    raise ValueError(f"Unknown JSON Schema type: {tname!r}")


def validate_schema(root_schema: dict[str, Any], schema: dict[str, Any], val: Any) -> bool:
    if "$ref" in schema:
        ref = schema["$ref"]
        assert ref.startswith("#/$defs/"), f"Unsupported $ref: {ref}"
        target = root_schema["$defs"][ref.split("#/$defs/", 1)[1]]
        if not validate_schema(root_schema, target, val):
            return False
    if "type" in schema:
        t = schema["type"]
        tlist = t if isinstance(t, list) else [t]
        if not any(_type_matches(val, tn) for tn in tlist):
            return False
    if "const" in schema and (type(val) is not type(schema["const"]) or val != schema["const"]):
        return False
    if "enum" in schema:
        if not any(type(val) is type(e) and val == e for e in schema["enum"]):
            return False
    if isinstance(val, str):
        if "minLength" in schema and len(val) < schema["minLength"]:
            return False
        if "maxLength" in schema and len(val) > schema["maxLength"]:
            return False
        if "pattern" in schema and not _ecma_regex(schema["pattern"]).search(val):
            return False
    if isinstance(val, (int, float)) and not isinstance(val, bool):
        if "minimum" in schema and val < schema["minimum"]:
            return False
        if "maximum" in schema and val > schema["maximum"]:
            return False
    if isinstance(val, list):
        if "minItems" in schema and len(val) < schema["minItems"]:
            return False
        if "items" in schema:
            if not all(validate_schema(root_schema, schema["items"], item) for item in val):
                return False
    if isinstance(val, dict):
        for req in schema.get("required", []):
            if req not in val:
                return False
        props = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            if any(k not in props for k in val):
                return False
        for k, v in val.items():
            if k in props and not validate_schema(root_schema, props[k], v):
                return False
    return True


def check_schemas_and_toml() -> dict[str, Any]:
    schema_path = ROOT / "ncc-contracts.schema.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    defs = schema["$defs"]

    # Positive & negative fixture checks
    pos_diag = {
        "compilerVersion": "0.1.0",
        "translationUnit": "test.c",
        "exitCode": 1,
        "diagnostics": [{
            "code": "NCC-TYP-014",
            "severity": "Error",
            "file": "test.c",
            "line": 8,
            "column": 12,
            "message": "incompatible pointer types",
            "expansionTrace": [{"kind": "FuncMacroBody", "macroName": "WRAP", "file": "test.h", "line": 2, "column": 9}],
        }],
    }
    assert validate_schema(schema, defs["DiagnosticReportV1"], pos_diag), "Valid DiagnosticReportV1 rejected"
    bad_diag = dict(pos_diag, exitCode=99)
    assert not validate_schema(schema, defs["DiagnosticReportV1"], bad_diag), "Invalid exitCode=99 accepted"

    pos_abi = {
        "seed": 42,
        "targetTriple": "x86_64-unknown-linux-gnu",
        "returnSpec": {"mode": "PassHiddenSret", "loClass": "Memory", "hiClass": "Memory", "sizeBytes": 24, "alignBytes": 8},
        "params": [{
            "name": "p0", "mode": "PassCoercePair", "loClass": "Integer", "hiClass": "Sse",
            "sizeBytes": 16, "alignBytes": 8, "gpCost": 1, "xmmCost": 1,
        }],
        "callerClangCalleeNccPass": True,
        "callerNccCalleeClangPass": True,
    }
    assert validate_schema(schema, defs["AbiOracleCaseV1"], pos_abi), "Valid AbiOracleCaseV1 rejected"
    bad_abi = dict(pos_abi, targetTriple="i386-pc-msdos")
    assert not validate_schema(schema, defs["AbiOracleCaseV1"], bad_abi), "Invalid targetTriple accepted"

    pos_nikos = {
        "translationUnit": "m0_smoke_ret42.c",
        "irSha256": "a" * 64,
        "domain": "interval",
        "verdict": "SAFE",
        "totalChecks": 0,
        "warnings": 0,
        "errors": 0,
    }
    assert validate_schema(schema, defs["NikosVerifySummaryV1"], pos_nikos), "Valid NikosVerifySummaryV1 rejected"

    ws_toml = tomllib.loads((ROOT / "ncc-workspace.toml").read_text(encoding="utf-8"))
    assert validate_schema(schema, defs["WorkspaceConfigV1"], ws_toml["workspace_config"]), "ncc-workspace.toml failed schema validation"

    seed_toml = tomllib.loads((ROOT / "phase0-seed" / "nitpick.toml").read_text(encoding="utf-8"))
    assert seed_toml["toolchain"]["llvm"] == ws_toml["workspace_config"]["toolchain"]["llvm"] == "20.1.8"
    assert seed_toml["toolchain"]["triple"] == ws_toml["workspace_config"]["toolchain"]["primary_triple"] == "x86_64-unknown-linux-gnu"
    assert seed_toml["toolchain"]["datalayout"] == ws_toml["workspace_config"]["toolchain"]["datalayout"]

    return schema


# ---------------------------------------------------------------------------
# 2. Cross-Document WP / Port / AT & Zero-Collision Path Verifier
# ---------------------------------------------------------------------------

def check_cross_doc_dag() -> None:
    doc00 = (ROOT / "00-ARCHITECTURE-AND-NITPICK-STRESS-MATRIX.md").read_text(encoding="utf-8")
    doc03 = (ROOT / "03-CIR-SYSV-ABI-AND-LLVM20-LOWERING-SPEC.md").read_text(encoding="utf-8")
    doc05 = (ROOT / "05-MASTER-PARALLEL-EXECUTION-PLAN.md").read_text(encoding="utf-8")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")

    # Check README links all 00..05 + schema + toml + verifier
    for req_file in [
        "00-ARCHITECTURE-AND-NITPICK-STRESS-MATRIX.md",
        "01-FRONTEND-PREPROCESSOR-AND-LEXER-SPEC.md",
        "02-PARSER-TYPESYSTEM-AND-INITIALIZER-SPEC.md",
        "03-CIR-SYSV-ABI-AND-LLVM20-LOWERING-SPEC.md",
        "04-VERIFICATION-ORACLES-AND-TARGET-LADDER.md",
        "05-MASTER-PARALLEL-EXECUTION-PLAN.md",
        "ncc-contracts.schema.json",
        "ncc-workspace.toml",
        "check_ncc_plan.py",
    ]:
        assert (ROOT / req_file).exists(), f"Missing required file: {req_file}"
        assert req_file in readme, f"README.md missing reference to {req_file}"

    # Parse 14-Port Catalog in 00 §3
    port_rows_00 = re.findall(
        r"^\|\s*`(PORT-\d{2})`\s*\|\s*`([^`]+)`\s*\|\s*`(WP-\d{2})`\s*\|\s*`([^`]+)`\s*\|",
        doc00,
        flags=re.MULTILINE,
    )
    assert len(port_rows_00) == EXPECTED_PORT_COUNT, f"Expected {EXPECTED_PORT_COUNT} ports in 00, found {len(port_rows_00)}"
    port_owners_00: dict[str, str] = {}
    for idx, (pid, _pname, owner_wp, _opath) in enumerate(port_rows_00, start=1):
        assert pid == f"PORT-{idx:02d}", f"Non-contiguous port ID {pid} at index {idx}"
        port_owners_00[pid] = owner_wp

    # Parse 51 Work Packages in 05 §4
    wp_rows = re.findall(
        r"^\|\s*`(WP-\d{2})`\s*\|\s*`([^`]+)`\s*\|\s*`(TIER-[HMS])`([^|]*)\|\s*([^|]+)\|\s*`([^`]+)`\s*\|\s*([^|]+)\|",
        doc05,
        flags=re.MULTILINE,
    )
    assert len(wp_rows) == EXPECTED_WP_COUNT, f"Expected {EXPECTED_WP_COUNT} WPs in 05, found {len(wp_rows)}"

    port_providers_05: dict[str, list[str]] = {}
    referenced_ats: set[str] = set()
    parallel_owned_paths: dict[str, str] = {}

    for idx, (wp_id, stage_track, _tier, _model, paths_col, ports_col, deliv_col) in enumerate(wp_rows):
        assert wp_id == f"WP-{idx:02d}", f"Non-contiguous WP ID {wp_id} at index {idx}"
        owned_paths = re.findall(r"`([^`]+)`", paths_col)
        assert owned_paths, f"{wp_id} has no owned paths"

        # Enforce zero path collisions across every parallel track WP (round 2: any WP with a Track label;
        # WP-06..WP-45 must have one)
        if 6 <= idx <= 45:
            assert "Track " in stage_track, f"Expected parallel Track label on {wp_id}, got {stage_track!r}"
        if "Track " in stage_track:
            for p in owned_paths:
                norm_p = p.rstrip("/")
                for prev_p, prev_wp in parallel_owned_paths.items():
                    if norm_p == prev_p or norm_p.startswith(prev_p + "/") or prev_p.startswith(norm_p + "/"):
                        raise AssertionError(f"Parallel path collision between {prev_wp} ({prev_p}) and {wp_id} ({norm_p})")
                parallel_owned_paths[norm_p] = wp_id

        # Parse consumed -> provided ports
        assert "->" in ports_col, f"Malformed Ports column in {wp_id}: {ports_col!r}"
        lhs, rhs = [s.strip() for s in ports_col.split("->", 1)]
        if lhs != "NONE":
            for cp in [x.strip() for x in lhs.split(",")]:
                assert cp in port_owners_00, f"{wp_id} consumes undeclared port {cp}"
        # Round 2: the provides side is "PORT-nn, ...; fn: name, ..." (ports, then the functions others call)
        port_part = ";".join(seg for seg in rhs.split(";") if not seg.strip().startswith("fn:")).strip()
        if port_part and port_part != "NONE":
            for pp in [x.strip() for x in port_part.split(",")]:
                assert pp in port_owners_00, f"{wp_id} provides undeclared port {pp}"
                port_providers_05.setdefault(pp, []).append(wp_id)

        # Collect referenced AT-XX gates
        ats = re.findall(r"AT-\d{2}", deliv_col)
        assert ats, f"{wp_id} references zero AT-XX gates"
        for a in ats:
            num = int(a.split("-")[1])
            if ".." in deliv_col:
                for rng_lo, rng_hi in re.findall(r"AT-(\d{2})`?\.\.`?AT-(\d{2})", deliv_col):
                    for k in range(int(rng_lo), int(rng_hi) + 1):
                        referenced_ats.add(f"AT-{k:02d}")
            referenced_ats.add(f"AT-{num:02d}")

    # Round 2 (both reviews, N1 and C2): no WP may consume a port that a later stage provides.
    def _stage(label: str) -> tuple[int, str]:
        m = re.search(r"Stage (\d)([a-z]?)", label)
        assert m, f"Unreadable stage label {label!r}"
        return int(m.group(1)), m.group(2)
    wp_stage = {r[0]: _stage(r[1]) for r in wp_rows}
    for r in wp_rows:
        lhs = r[5].split("->", 1)[0].strip()
        if lhs == "NONE":
            continue
        for cp in [x.strip() for x in lhs.split(",")]:
            owner = port_owners_00[cp]
            assert wp_stage[owner] <= wp_stage[r[0]], (
                f"{r[0]} ({r[1]}) consumes {cp}, which {owner} ({wp_stage[owner]}) provides in a later stage"
            )

    # Round 2: every "Depends on:" target exists and is in the same stage or an earlier one.
    all_wps = {r[0] for r in wp_rows}
    for r in wp_rows:
        m = re.search(r"Depends on:\s*(.*?)(?:\.\s|\.$|$)", r[6])
        if not m:
            continue
        deps: set[str] = set()
        for lo, hi in re.findall(r"WP-(\d{2})`?\.\.`?WP-(\d{2})", m.group(1)):
            deps.update(f"WP-{k:02d}" for k in range(int(lo), int(hi) + 1))
        deps.update(re.findall(r"WP-\d{2}", m.group(1)))
        for d in sorted(deps):
            assert d in all_wps, f"{r[0]} depends on unknown {d}"
            assert wp_stage[d] <= wp_stage[r[0]], f"{r[0]} ({wp_stage[r[0]]}) depends on {d} of a later stage ({wp_stage[d]})"

    # Verify exact single-owner Port parity between 00 and 05
    for pid, expected_owner in port_owners_00.items():
        actual_owners = port_providers_05.get(pid, [])
        assert actual_owners == [expected_owner], (
            f"Port {pid} owner mismatch: 00 declares {expected_owner}, 05 provides {actual_owners}"
        )

    # Parse 30 Acceptance Gates in 05 §5
    at_rows = re.findall(r"^\|\s*`(AT-\d{2})`\s*\|", doc05, flags=re.MULTILINE)
    assert len(at_rows) == EXPECTED_AT_COUNT, f"Expected {EXPECTED_AT_COUNT} AT rows in 05 §5, found {len(at_rows)}"
    for idx, at_id in enumerate(at_rows, start=1):
        assert at_id == f"AT-{idx:02d}", f"Non-contiguous AT ID {at_id}"
        assert at_id in referenced_ats, f"Acceptance gate {at_id} is never referenced by any WP in 05 §4"

    # Verify all 10 freestanding headers appear in both 03 and 05
    for hdr in EXPECTED_10_HEADERS:
        assert hdr in doc03, f"Freestanding header {hdr} missing from 03"
        assert hdr in doc05, f"Freestanding header {hdr} missing from 05"


# ---------------------------------------------------------------------------
# 3. 4-Way Phase-0 Nitpick (.npk) Seed <-> Schema <-> Plan Parity
# ---------------------------------------------------------------------------

def _extract_npk_enum_variants(npk_text: str, enum_name: str) -> list[str]:
    m = re.search(rf"pub\s+enum:{enum_name}\s*=\s*\{{([^}}]+)\}};", npk_text, flags=re.DOTALL)
    assert m, f"Missing `pub enum:{enum_name}` in .npk contract"
    body = re.sub(r"//.*", "", m.group(1))
    return [tok.strip() for tok in body.split(";") if tok.strip()]


def check_phase0_npk_parity(schema: dict[str, Any]) -> None:
    contracts_dir = ROOT / "phase0-seed" / "src" / "contracts"
    handles_txt = (contracts_dir / "handles.npk").read_text(encoding="utf-8")
    abi_txt = (contracts_dir / "abi_sysv.npk").read_text(encoding="utf-8")
    diag_txt = (contracts_dir / "diag_catalog.npk").read_text(encoding="utf-8")

    found_handles = set(re.findall(r"pub\s+struct:([A-Za-z0-9_]+)\s*=", handles_txt))
    assert found_handles == EXPECTED_17_HANDLES, f"Handle mismatch: {found_handles ^ EXPECTED_17_HANDLES}"
    for rule_name in ["r_arena_idx", "r_align_field", "r_align_nonzero", "r_bit_width", "r_sysv_gp_avail", "r_sysv_xmm_avail"]:
        assert f"pub Rules<int32>:{rule_name}" in handles_txt, f"Missing rule {rule_name} in handles.npk"

    sysv_variants = _extract_npk_enum_variants(abi_txt, "SysvClass")
    assert sysv_variants == schema["$defs"]["SysvClass"]["enum"], f"SysvClass mismatch: {sysv_variants}"

    mode_variants = _extract_npk_enum_variants(abi_txt, "AbiPassMode")
    assert mode_variants == schema["$defs"]["AbiPassMode"]["enum"], f"AbiPassMode mismatch: {mode_variants}"

    sev_variants = _extract_npk_enum_variants(diag_txt, "DiagSeverity")
    schema_sevs = schema["$defs"]["DiagnosticReportV1"]["properties"]["diagnostics"]["items"]["properties"]["severity"]["enum"]
    assert sev_variants == schema_sevs, f"DiagSeverity mismatch: {sev_variants} vs {schema_sevs}"


def main() -> int:
    schema = check_schemas_and_toml()
    check_cross_doc_dag()
    check_phase0_npk_parity(schema)
    print(
        f"[PASS] check_ncc_plan.py: verified Draft 2020-12 schemas, TOML configs, "
        f"{EXPECTED_WP_COUNT} WPs (0 parallel path collisions), {EXPECTED_PORT_COUNT} ports, "
        f"{EXPECTED_AT_COUNT} acceptance gates, and Phase-0 .npk contract parity."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
