from pathlib import Path


def replace_once(path: str, old: str, new: str, label: str) -> None:
    p = Path(path)
    source = p.read_text(encoding="utf-8-sig")
    count = source.count(old)
    if count != 1:
        raise RuntimeError(f"{label}: expected one exact match in {path}, found {count}")
    p.write_text(source.replace(old, new, 1), encoding="utf-8")


# 1) Add a dedicated CLI mode. It implies both --basinkv and --basinkv-qsa.
replace_once(
    "polystrata/engine/src/poly/engine.hpp",
    "    bool basinkv_qsa = false;     ///< BasinKV block selection from the model's own QSA indexer instead of Quest/Sphere\n"
    "                                  ///< (--basinkv-qsa, qwen4exp); keeps the learned indexer resident and scores blocks with it\n",
    "    bool basinkv_qsa = false;     ///< BasinKV block selection from the model's own QSA indexer instead of Quest/Sphere\n"
    "                                  ///< (--basinkv-qsa, qwen4exp); keeps the learned indexer resident and scores blocks with it\n"
    "    bool basinkv_qsa_prefill_only = false; ///< QSA-sparse selection for Prefill; Quest lookahead for Decode\n",
    "Options field",
)

replace_once(
    "polystrata/engine/src/poly/main.cpp",
    '                 "  --basinkv-qsa          pick BasinKV\'s blocks with the model\'s own QSA indexer instead of the quest /\\n"\n'
    '                 "                         sphere index (qwen4exp; keeps trunk indexers resident; eager decode, no CUDA graph)\\n"\n',
    '                 "  --basinkv-qsa          pick BasinKV\'s blocks with the model\'s own QSA indexer instead of the quest /\\n"\n'
    '                 "                         sphere index (qwen4exp; keeps trunk indexers resident; eager decode, no CUDA graph)\\n"\n'
    '                 "  --basinkv-qsa-prefill-only  use QSA-sparse selection during prompt Prefill only; Decode uses Quest\\n"\n'
    '                 "                              and remains eligible for CUDA Graph (Qwen4; implies --basinkv --basinkv-qsa)\\n"\n',
    "CLI help",
)

replace_once(
    "polystrata/engine/src/poly/main.cpp",
    '        else if (a == "--basinkv-qsa") o.basinkv_qsa = true;\n',
    '        else if (a == "--basinkv-qsa") o.basinkv_qsa = true;\n'
    '        else if (a == "--basinkv-qsa-prefill-only") { o.basinkv = true; o.basinkv_qsa = true; o.basinkv_qsa_prefill_only = true; }\n',
    "CLI parser",
)

# 2) Expose the mode in Qwen4 and re-enable graph eligibility for the split mode.
replace_once(
    "polystrata/engine/src/poly/qwen4.hpp",
    "    bool basinkv_qsa_on() const { return opt_.basinkv && opt_.basinkv_qsa; }\n",
    "    bool basinkv_qsa_on() const { return opt_.basinkv && opt_.basinkv_qsa; }\n"
    "    bool basinkv_qsa_prefill_only_on() const { return basinkv_qsa_on() && opt_.basinkv_qsa_prefill_only; }\n",
    "Qwen4 mode helper",
)

replace_once(
    "polystrata/engine/src/poly/qwen4.cpp",
    "    return n >= 1 && n < kStageRows && !basinkv_qsa_on() && pool && pool->is_using_uva();\n",
    "    return n >= 1 && n < kStageRows && (!basinkv_qsa_on() || basinkv_qsa_prefill_only_on()) &&\n"
    "           pool && pool->is_using_uva();\n",
    "CUDA Graph eligibility",
)

replace_once(
    "polystrata/engine/src/poly/qwen4.cpp",
    "        cfg.summary_first_layer = (cfg.external_scores && n_basin_qsa > 0 && basin_qsa_prefix) ? n_basin_qsa : 0;\n",
    "        // Full QSA mode can omit Quest summaries; Prefill-only must retain them for Decode's Quest lookahead.\n"
    "        cfg.summary_first_layer = (!opt_.basinkv_qsa_prefill_only && cfg.external_scores && n_basin_qsa > 0 && basin_qsa_prefix) ? n_basin_qsa : 0;\n",
    "Quest summaries retained for Decode",
)

# 3) Allocate the existing 8-probe sparse-Prefill scratch on CUDA too, not only behind the Metal env flag.
p = Path("polystrata/engine/src/poly/qwen4.cpp")
source = p.read_text(encoding="utf-8-sig")
old_alloc = (
    "#if defined(STRATA_GPU_METAL)\n"
    '                const char* qsa_pf_env = std::getenv("STRATA_METAL_BASINKV_QSA_PREFILL");\n'
    "                const bool qsa_pf_on = parse_metal_basinkv_qsa_prefill_env(qsa_pf_env);\n"
    "                if (qsa_pf_on && cfg.block_size > 0 && idx_heads_ > 0 && idx_dim_ > 0) {\n"
)
new_alloc = (
    "                if (opt_.basinkv_qsa_prefill_only && cfg.block_size > 0 && idx_heads_ > 0 && idx_dim_ > 0) {\n"
)
if source.count(old_alloc) != 1:
    raise RuntimeError(f"QSA scratch allocation prologue: expected one match, found {source.count(old_alloc)}")
source = source.replace(old_alloc, new_alloc, 1)

old_warning = (
    "                    std::fprintf(stderr,\n"
    '                                 "strata-poly: warning: STRATA_METAL_BASINKV_QSA_PREFILL is an experimental approximate prefill path "\n'
    '                                 "that can degrade long-context multi-key recall; prefer --kv nvfp4 for Qwen4 memory savings\\n");\n'
)
new_warning = (
    "                    std::fprintf(stderr,\n"
    '                                 "strata-poly: warning: BasinKV-QSA sparse Prefill is experimental and approximate; "\n'
    '                                 "it can degrade long-context multi-key recall\\n");\n'
)
if source.count(old_warning) != 1:
    raise RuntimeError(f"QSA Prefill warning: expected one match, found {source.count(old_warning)}")
source = source.replace(old_warning, new_warning, 1)

boundary = (
    '                }\n#endif\n'
    '                std::fprintf(stderr, "strata-poly: Qwen4 BasinKV-QSA: trunk indexer resident'
)
if source.count(boundary) != 1:
    raise RuntimeError(f"QSA allocation #endif boundary: expected one match, found {source.count(boundary)}")
source = source.replace(
    boundary,
    '                }\n'
    '                std::fprintf(stderr, "strata-poly: Qwen4 BasinKV-QSA Prefill-only: CUDA scratch ready; Decode uses Quest lookahead and CUDA Graph is eligible\\n");\n'
    '                std::fprintf(stderr, "strata-poly: Qwen4 BasinKV-QSA: trunk indexer resident',
    1,
)
p.write_text(source, encoding="utf-8")


# 4) Keep QSA indexer projections/pool current for saved conversation state, but use its block
# selector only during prompt Prefill. Decode continues to use BasinKV's ordinary Quest selector.
source = p.read_text(encoding="utf-8")
fn_start = source.index("void Qwen4::attn_basinkv(Block& B, CacheSlot& S, int il, int64_t pos, int n) {")
fn_end = source.index("\nvoid Qwen4::attn(Block& B, CacheSlot& S, int il, int64_t pos, int n) {", fn_start)
fn = source[fn_start:fn_end]

old_sel = "    const bool use_qsa_sel = layer_uses_basinkv_qsa(il) && has_idx_pool(S) && basin_qsa_buf_ != nullptr;\n"
new_sel = (
    "    const bool use_qsa_sel = layer_uses_basinkv_qsa(il) && has_idx_pool(S) && basin_qsa_buf_ != nullptr;\n"
    "    const bool qsa_prefill_phase = !graph_cap && !in_step_ && !windowed_ && !in_keep_replay_;\n"
    "    const bool use_qsa_select = use_qsa_sel &&\n"
    "        (!basinkv_qsa_prefill_only_on() || qsa_prefill_phase);\n"
)
if fn.count(old_sel) != 1:
    raise RuntimeError(f"attn_basinkv selector declaration: expected one match, found {fn.count(old_sel)}")
fn = fn.replace(old_sel, new_sel, 1)

if fn.count("if (use_qsa_sel) basin_qsa_select") != 3:
    raise RuntimeError("Expected exactly three single/windowed/final BasinKV QSA selector calls.")
fn = fn.replace("if (use_qsa_sel) basin_qsa_select", "if (use_qsa_select) basin_qsa_select")

if fn.count("if (use_qsa_sel && pos >= basin_stage_rows_") != 1:
    raise RuntimeError("Expected exactly one long-Prefill QSA sparse-attention branch.")
fn = fn.replace(
    "if (use_qsa_sel && pos >= basin_stage_rows_",
    "if (use_qsa_select && pos >= basin_stage_rows_",
    1,
)

source = source[:fn_start] + fn + source[fn_end:]
p.write_text(source, encoding="utf-8")

print("PASS: added --basinkv-qsa-prefill-only (implies --basinkv and --basinkv-qsa).")
print("PASS: CUDA allocates QSA probe buffers, device-selected-block buffer and pinned H2D staging.")
print("PASS: QSA indexer state is maintained; only Prefill uses QSA block selection; Decode uses Quest.")
print("PASS: Decode graph capture is eligible in Prefill-only mode.")
